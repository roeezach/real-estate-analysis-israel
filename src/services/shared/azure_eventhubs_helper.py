# Azure Event Hubs Helper
# Configures Kafka client to work with Azure Event Hubs

import os
from typing import Dict, Any


def get_kafka_config() -> Dict[str, Any]:
    """
    Get Kafka configuration that works with both local Kafka and Azure Event Hubs
    
    Returns:
        Dict with Kafka configuration
    """
    kafka_broker = os.getenv("KAFKA_BROKER", "localhost:9092")
    eventhub_connection_string = os.getenv("EVENTHUB_CONNECTION_STRING")
    
    # Base configuration
    config = {
        "bootstrap_servers": kafka_broker,
        "client_id": os.getenv("SERVICE_NAME", "realestate-service"),
    }
    
    # Azure Event Hubs requires SASL/SSL authentication
    if "servicebus.windows.net" in kafka_broker or eventhub_connection_string:
        # Parse connection string for Event Hubs
        if eventhub_connection_string:
            # Extract key from connection string
            # Format: Endpoint=sb://namespace.servicebus.windows.net/;SharedAccessKeyName=...;SharedAccessKey=...
            parts = dict(item.split("=", 1) for item in eventhub_connection_string.split(";") if "=" in item)
            
            shared_access_key_name = parts.get("SharedAccessKeyName", "RootManageSharedAccessKey")
            shared_access_key = parts.get("SharedAccessKey", "")
            
            config.update({
                "security_protocol": "SASL_SSL",
                "sasl_mechanism": "PLAIN",
                "sasl_plain_username": "$ConnectionString",
                "sasl_plain_password": eventhub_connection_string,
            })
        else:
            # Use simpler format if only broker is provided
            config.update({
                "security_protocol": "SASL_SSL",
                "sasl_mechanism": "PLAIN",
            })
    
    return config


def get_consumer_config(group_id: str, **kwargs) -> Dict[str, Any]:
    """
    Get Kafka consumer configuration
    
    Args:
        group_id: Consumer group ID
        **kwargs: Additional consumer configuration
        
    Returns:
        Dict with consumer configuration
    """
    config = get_kafka_config()
    config.update({
        "group_id": group_id,
        "auto_offset_reset": "earliest",
        "enable_auto_commit": False,  # Manual commit for reliability
        **kwargs
    })
    return config


def get_producer_config(**kwargs) -> Dict[str, Any]:
    """
    Get Kafka producer configuration
    
    Args:
        **kwargs: Additional producer configuration
        
    Returns:
        Dict with producer configuration
    """
    config = get_kafka_config()
    config.update({
        "acks": "all",  # Wait for all replicas
        "retries": 3,
        "max_in_flight_requests_per_connection": 1,  # Ensure ordering
        **kwargs
    })
    return config
