"""
Messaging abstraction layer - supports both Event Hubs and Storage Queues
Automatically detects which backend is available and uses it
"""
import os
import logging
from typing import Any, Dict, List, Optional, Callable
from enum import Enum

logger = logging.getLogger(__name__)


class MessagingBackend(Enum):
    """Available messaging backends"""
    EVENT_HUBS = "eventhubs"
    STORAGE_QUEUES = "storage_queues"


def detect_messaging_backend() -> MessagingBackend:
    """
    Detect which messaging backend is configured
    
    Priority:
    1. EVENT_HUBS if EVENTHUB_CONNECTION_STRING is set
    2. STORAGE_QUEUES if AZURE_STORAGE_CONNECTION_STRING is set
    
    Returns:
        MessagingBackend enum value
        
    Raises:
        ValueError: If no messaging backend is configured
    """
    if os.getenv("EVENTHUB_CONNECTION_STRING"):
        logger.info("Using Event Hubs messaging backend")
        return MessagingBackend.EVENT_HUBS
    elif os.getenv("AZURE_STORAGE_CONNECTION_STRING") or os.getenv("STORAGE_CONNECTION_STRING"):
        logger.info("Using Storage Queues messaging backend (low-cost mode)")
        return MessagingBackend.STORAGE_QUEUES
    else:
        raise ValueError(
            "No messaging backend configured. Set either:\n"
            "  - EVENTHUB_CONNECTION_STRING for Event Hubs, or\n"
            "  - AZURE_STORAGE_CONNECTION_STRING for Storage Queues"
        )


class MessagingProducer:
    """
    Unified messaging producer interface
    Automatically uses Event Hubs or Storage Queues based on configuration
    """
    
    def __init__(self, topic_or_queue_name: str):
        """
        Initialize producer
        
        Args:
            topic_or_queue_name: Name of the topic (Event Hubs) or queue (Storage Queues)
        """
        self.topic_or_queue_name = topic_or_queue_name
        self.backend = detect_messaging_backend()
        self._producer = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        
    async def connect(self):
        """Connect to the messaging backend"""
        if self.backend == MessagingBackend.EVENT_HUBS:
            from .azure_eventhubs_helper import create_producer
            self._producer = await create_producer(self.topic_or_queue_name)
        else:  # STORAGE_QUEUES
            from .azure_storage_queue_helper import create_producer
            self._producer = await create_producer(self.topic_or_queue_name)
            
        logger.info(f"Connected producer to {self.topic_or_queue_name} using {self.backend.value}")
        
    async def send_message(self, message: Dict[str, Any]):
        """
        Send a message
        
        Args:
            message: Dictionary to send
        """
        if not self._producer:
            raise RuntimeError("Producer not connected. Call connect() first.")
            
        await self._producer.send_message(message)
        
    async def send_batch(self, messages: List[Dict[str, Any]]):
        """
        Send multiple messages
        
        Args:
            messages: List of dictionaries to send
        """
        if not self._producer:
            raise RuntimeError("Producer not connected. Call connect() first.")
            
        await self._producer.send_batch(messages)
        
    async def close(self):
        """Close the producer"""
        if self._producer:
            await self._producer.close()
            self._producer = None


class MessagingConsumer:
    """
    Unified messaging consumer interface
    Automatically uses Event Hubs or Storage Queues based on configuration
    """
    
    def __init__(
        self,
        topic_or_queue_name: str,
        consumer_group: str = "$Default",
        max_messages: int = 10
    ):
        """
        Initialize consumer
        
        Args:
            topic_or_queue_name: Name of the topic (Event Hubs) or queue (Storage Queues)
            consumer_group: Consumer group name (Event Hubs only, ignored for Storage Queues)
            max_messages: Maximum messages to retrieve per poll
        """
        self.topic_or_queue_name = topic_or_queue_name
        self.consumer_group = consumer_group
        self.max_messages = max_messages
        self.backend = detect_messaging_backend()
        self._consumer = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        
    async def connect(self):
        """Connect to the messaging backend"""
        if self.backend == MessagingBackend.EVENT_HUBS:
            from .azure_eventhubs_helper import create_consumer
            self._consumer = await create_consumer(
                self.topic_or_queue_name,
                self.consumer_group
            )
        else:  # STORAGE_QUEUES
            from .azure_storage_queue_helper import create_consumer
            self._consumer = await create_consumer(
                self.topic_or_queue_name,
                max_messages=self.max_messages
            )
            
        logger.info(f"Connected consumer to {self.topic_or_queue_name} using {self.backend.value}")
        
    async def receive_messages(
        self,
        callback: Callable[[Dict[str, Any]], None],
        error_callback: Optional[Callable[[Exception], None]] = None
    ):
        """
        Receive and process messages
        
        Args:
            callback: Function to call for each message
            error_callback: Function to call on errors
        """
        if not self._consumer:
            raise RuntimeError("Consumer not connected. Call connect() first.")
            
        await self._consumer.receive_messages(callback, error_callback)
        
    async def stop(self):
        """Stop consuming messages"""
        if self._consumer:
            await self._consumer.stop()
            
    async def close(self):
        """Close the consumer"""
        if self._consumer:
            await self._consumer.close()
            self._consumer = None


# Convenience functions
async def create_producer(topic_or_queue_name: str) -> MessagingProducer:
    """
    Create and connect a messaging producer
    
    Args:
        topic_or_queue_name: Name of the topic or queue
        
    Returns:
        Connected producer
    """
    producer = MessagingProducer(topic_or_queue_name)
    await producer.connect()
    return producer


async def create_consumer(
    topic_or_queue_name: str,
    consumer_group: str = "$Default",
    max_messages: int = 10
) -> MessagingConsumer:
    """
    Create and connect a messaging consumer
    
    Args:
        topic_or_queue_name: Name of the topic or queue
        consumer_group: Consumer group name (Event Hubs only)
        max_messages: Maximum messages to retrieve per poll
        
    Returns:
        Connected consumer
    """
    consumer = MessagingConsumer(
        topic_or_queue_name,
        consumer_group,
        max_messages
    )
    await consumer.connect()
    return consumer
