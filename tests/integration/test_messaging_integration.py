"""
Integration tests for messaging abstraction layer
Tests both Storage Queues and Event Hubs (if available)
"""
import pytest
import asyncio
import os
from src.services.shared.messaging_abstraction import (
    MessagingProducer,
    MessagingConsumer,
    detect_messaging_backend,
    MessagingBackend
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_detect_messaging_backend():
    """Test messaging backend detection"""
    # Should detect based on environment variables
    backend = detect_messaging_backend()
    assert backend in [MessagingBackend.EVENT_HUBS, MessagingBackend.STORAGE_QUEUES]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_producer_consumer_flow():
    """Test end-to-end producer-consumer flow"""
    queue_name = "test-queue"
    test_message = {
        "test_id": "123",
        "data": "Hello, World!",
        "timestamp": "2024-01-01T00:00:00Z"
    }
    
    received_messages = []
    
    def message_callback(message):
        """Callback to collect received messages"""
        received_messages.append(message)
    
    # Create producer and send message
    async with MessagingProducer(queue_name) as producer:
        await producer.send_message(test_message)
    
    # Create consumer and receive message
    async with MessagingConsumer(queue_name) as consumer:
        # Start consuming in background
        consume_task = asyncio.create_task(
            consumer.receive_messages(message_callback)
        )
        
        # Wait for message to be received (with timeout)
        for _ in range(30):  # 30 seconds timeout
            if received_messages:
                break
            await asyncio.sleep(1)
        
        # Stop consumer
        await consumer.stop()
        await consume_task
    
    # Verify message was received
    assert len(received_messages) == 1
    assert received_messages[0]["test_id"] == test_message["test_id"]
    assert received_messages[0]["data"] == test_message["data"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_batch_send():
    """Test sending multiple messages in batch"""
    queue_name = "test-batch-queue"
    test_messages = [
        {"id": 1, "data": "Message 1"},
        {"id": 2, "data": "Message 2"},
        {"id": 3, "data": "Message 3"}
    ]
    
    received_messages = []
    
    def message_callback(message):
        """Callback to collect received messages"""
        received_messages.append(message)
    
    # Send batch
    async with MessagingProducer(queue_name) as producer:
        await producer.send_batch(test_messages)
    
    # Receive messages
    async with MessagingConsumer(queue_name, max_messages=10) as consumer:
        consume_task = asyncio.create_task(
            consumer.receive_messages(message_callback)
        )
        
        # Wait for all messages (with timeout)
        for _ in range(30):
            if len(received_messages) >= len(test_messages):
                break
            await asyncio.sleep(1)
        
        await consumer.stop()
        await consume_task
    
    # Verify all messages received
    assert len(received_messages) == len(test_messages)
    
    # Verify message content (order may vary)
    received_ids = {msg["id"] for msg in received_messages}
    expected_ids = {msg["id"] for msg in test_messages}
    assert received_ids == expected_ids


@pytest.mark.integration
@pytest.mark.asyncio
async def test_error_handling():
    """Test error handling in consumer"""
    queue_name = "test-error-queue"
    test_message = {"data": "test"}
    
    errors = []
    
    def message_callback(message):
        """Callback that raises an error"""
        raise ValueError("Test error")
    
    def error_callback(error):
        """Callback to collect errors"""
        errors.append(error)
    
    # Send message
    async with MessagingProducer(queue_name) as producer:
        await producer.send_message(test_message)
    
    # Try to consume with error
    async with MessagingConsumer(queue_name) as consumer:
        consume_task = asyncio.create_task(
            consumer.receive_messages(message_callback, error_callback)
        )
        
        # Wait for error
        for _ in range(10):
            if errors:
                break
            await asyncio.sleep(1)
        
        await consumer.stop()
        await consume_task
    
    # Verify error was caught
    assert len(errors) > 0
    assert isinstance(errors[0], ValueError)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_multiple_consumers():
    """Test multiple consumers on same queue"""
    queue_name = "test-multi-consumer-queue"
    test_messages = [{"id": i, "data": f"Message {i}"} for i in range(10)]
    
    consumer1_messages = []
    consumer2_messages = []
    
    def consumer1_callback(message):
        consumer1_messages.append(message)
    
    def consumer2_callback(message):
        consumer2_messages.append(message)
    
    # Send messages
    async with MessagingProducer(queue_name) as producer:
        await producer.send_batch(test_messages)
    
    # Start two consumers
    async with MessagingConsumer(queue_name) as consumer1, \
               MessagingConsumer(queue_name) as consumer2:
        
        task1 = asyncio.create_task(
            consumer1.receive_messages(consumer1_callback)
        )
        task2 = asyncio.create_task(
            consumer2.receive_messages(consumer2_callback)
        )
        
        # Wait for all messages to be consumed
        for _ in range(30):
            total_received = len(consumer1_messages) + len(consumer2_messages)
            if total_received >= len(test_messages):
                break
            await asyncio.sleep(1)
        
        await consumer1.stop()
        await consumer2.stop()
        await task1
        await task2
    
    # Verify all messages were consumed
    total_received = len(consumer1_messages) + len(consumer2_messages)
    assert total_received == len(test_messages)
    
    # Note: With Storage Queues, messages may be processed by either consumer
    # With Event Hubs, each consumer gets all messages (different consumer groups)
