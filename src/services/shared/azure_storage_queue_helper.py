"""
Azure Storage Queue Helper - Low-cost alternative to Event Hubs
Provides similar interface to azure_eventhubs_helper.py for easy migration
"""
import json
import logging
import os
from typing import Any, Dict, List, Optional, Callable
from azure.storage.queue import QueueServiceClient, QueueClient, BinaryBase64EncodePolicy
from azure.core.exceptions import ResourceNotFoundError, AzureError
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class StorageQueueProducer:
    """Producer for Azure Storage Queues (alternative to Event Hubs producer)"""
    
    def __init__(self, connection_string: str, queue_name: str):
        """
        Initialize Storage Queue producer
        
        Args:
            connection_string: Azure Storage connection string
            queue_name: Name of the queue
        """
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.queue_client: Optional[QueueClient] = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        
    async def connect(self):
        """Connect to the queue"""
        try:
            # Create queue client
            self.queue_client = QueueClient.from_connection_string(
                self.connection_string,
                self.queue_name,
                message_encode_policy=BinaryBase64EncodePolicy()
            )
            
            # Create queue if it doesn't exist
            try:
                await asyncio.to_thread(self.queue_client.create_queue)
                logger.info(f"Created queue: {self.queue_name}")
            except ResourceNotFoundError:
                logger.info(f"Queue already exists: {self.queue_name}")
                
        except Exception as e:
            logger.error(f"Failed to connect to queue {self.queue_name}: {e}")
            raise
            
    async def send_message(self, message: Dict[str, Any]):
        """
        Send a message to the queue
        
        Args:
            message: Dictionary to send (will be JSON serialized)
        """
        if not self.queue_client:
            raise RuntimeError("Producer not connected. Call connect() first.")
            
        try:
            # Add metadata
            message_with_metadata = {
                "body": message,
                "timestamp": datetime.utcnow().isoformat(),
                "queue": self.queue_name
            }
            
            # Serialize to JSON
            message_json = json.dumps(message_with_metadata)
            
            # Send to queue
            await asyncio.to_thread(
                self.queue_client.send_message,
                message_json
            )
            
            logger.debug(f"Sent message to queue {self.queue_name}")
            
        except Exception as e:
            logger.error(f"Failed to send message to queue {self.queue_name}: {e}")
            raise
            
    async def send_batch(self, messages: List[Dict[str, Any]]):
        """
        Send multiple messages to the queue
        
        Note: Storage Queues don't have native batch support,
        so we send them one by one
        
        Args:
            messages: List of dictionaries to send
        """
        for message in messages:
            await self.send_message(message)
            
    async def close(self):
        """Close the producer"""
        self.queue_client = None
        logger.info(f"Closed producer for queue {self.queue_name}")


class StorageQueueConsumer:
    """Consumer for Azure Storage Queues (alternative to Event Hubs consumer)"""
    
    def __init__(
        self,
        connection_string: str,
        queue_name: str,
        consumer_group: str = "$Default",  # Ignored for Storage Queues
        max_messages: int = 10,
        visibility_timeout: int = 30
    ):
        """
        Initialize Storage Queue consumer
        
        Args:
            connection_string: Azure Storage connection string
            queue_name: Name of the queue
            consumer_group: Ignored (for compatibility with Event Hubs interface)
            max_messages: Maximum messages to retrieve per poll
            visibility_timeout: Seconds to hide message after retrieval
        """
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.max_messages = max_messages
        self.visibility_timeout = visibility_timeout
        self.queue_client: Optional[QueueClient] = None
        self._running = False
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        
    async def connect(self):
        """Connect to the queue"""
        try:
            # Create queue client
            self.queue_client = QueueClient.from_connection_string(
                self.connection_string,
                self.queue_name,
                message_encode_policy=BinaryBase64EncodePolicy()
            )
            
            # Create queue if it doesn't exist
            try:
                await asyncio.to_thread(self.queue_client.create_queue)
                logger.info(f"Created queue: {self.queue_name}")
            except ResourceNotFoundError:
                logger.info(f"Queue already exists: {self.queue_name}")
                
        except Exception as e:
            logger.error(f"Failed to connect to queue {self.queue_name}: {e}")
            raise
            
    async def receive_messages(
        self,
        callback: Callable[[Dict[str, Any]], None],
        error_callback: Optional[Callable[[Exception], None]] = None
    ):
        """
        Receive messages from the queue and process them
        
        Args:
            callback: Function to call for each message
            error_callback: Function to call on errors
        """
        if not self.queue_client:
            raise RuntimeError("Consumer not connected. Call connect() first.")
            
        self._running = True
        logger.info(f"Started consuming from queue {self.queue_name}")
        
        while self._running:
            try:
                # Receive messages
                messages = await asyncio.to_thread(
                    self.queue_client.receive_messages,
                    messages_per_page=self.max_messages,
                    visibility_timeout=self.visibility_timeout
                )
                
                # Process each message
                for message in messages:
                    try:
                        # Parse JSON
                        message_data = json.loads(message.content)
                        
                        # Extract body (for compatibility with Event Hubs format)
                        body = message_data.get("body", message_data)
                        
                        # Call callback
                        await asyncio.to_thread(callback, body)
                        
                        # Delete message after successful processing
                        await asyncio.to_thread(
                            self.queue_client.delete_message,
                            message
                        )
                        
                        logger.debug(f"Processed and deleted message from {self.queue_name}")
                        
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse message JSON: {e}")
                        if error_callback:
                            await asyncio.to_thread(error_callback, e)
                        # Delete malformed message
                        await asyncio.to_thread(
                            self.queue_client.delete_message,
                            message
                        )
                        
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")
                        if error_callback:
                            await asyncio.to_thread(error_callback, e)
                        # Message will become visible again after timeout
                        
                # Sleep briefly if no messages
                if not messages:
                    await asyncio.sleep(1)
                    
            except Exception as e:
                logger.error(f"Error receiving messages from queue {self.queue_name}: {e}")
                if error_callback:
                    await asyncio.to_thread(error_callback, e)
                await asyncio.sleep(5)  # Back off on errors
                
    async def stop(self):
        """Stop consuming messages"""
        self._running = False
        logger.info(f"Stopping consumer for queue {self.queue_name}")
        
    async def close(self):
        """Close the consumer"""
        await self.stop()
        self.queue_client = None
        logger.info(f"Closed consumer for queue {self.queue_name}")


def get_storage_connection_string() -> str:
    """
    Get Azure Storage connection string from environment
    
    Returns:
        Connection string
        
    Raises:
        ValueError: If connection string not found
    """
    conn_str = os.getenv("AZURE_STORAGE_CONNECTION_STRING") or os.getenv("STORAGE_CONNECTION_STRING")
    
    if not conn_str:
        raise ValueError(
            "Azure Storage connection string not found. "
            "Set AZURE_STORAGE_CONNECTION_STRING or STORAGE_CONNECTION_STRING environment variable."
        )
        
    return conn_str


async def create_producer(queue_name: str) -> StorageQueueProducer:
    """
    Create and connect a Storage Queue producer
    
    Args:
        queue_name: Name of the queue
        
    Returns:
        Connected producer
    """
    conn_str = get_storage_connection_string()
    producer = StorageQueueProducer(conn_str, queue_name)
    await producer.connect()
    return producer


async def create_consumer(
    queue_name: str,
    max_messages: int = 10,
    visibility_timeout: int = 30
) -> StorageQueueConsumer:
    """
    Create and connect a Storage Queue consumer
    
    Args:
        queue_name: Name of the queue
        max_messages: Maximum messages to retrieve per poll
        visibility_timeout: Seconds to hide message after retrieval
        
    Returns:
        Connected consumer
    """
    conn_str = get_storage_connection_string()
    consumer = StorageQueueConsumer(
        conn_str,
        queue_name,
        max_messages=max_messages,
        visibility_timeout=visibility_timeout
    )
    await consumer.connect()
    return consumer
