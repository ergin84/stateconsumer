"""
Configuration for StateConsumer service
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """StateConsumer service configuration"""
    
    # =========================================================================
    # Service Configuration
    # =========================================================================
    SERVICE_NAME: str = "stateconsumer"
    SERVICE_VERSION: str = "1.0.0"
    SERVICE_PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    
    # =========================================================================
    # Nuvla Configuration
    # =========================================================================
    NUVLA_ENDPOINT: str = "https://nuvla.io"
    NUVLA_KEY: str
    NUVLA_SECRET: str
    
    # =========================================================================
    # Nuvla MQTT Configuration
    # =========================================================================
    NUVLA_MQTT_BROKER: str = "91.134.104.104"
    NUVLA_MQTT_PORT: int = 1883
    NUVLA_MQTT_TOPIC: str = "test/topic"
    
    # =========================================================================
    # S3/SkyStore Configuration
    # =========================================================================
    S3_ENDPOINT: str = "http://79.137.10.118:8002"
    S3_BUCKET: str = "data-catalogue"
    S3_ACCESS_KEY: str
    S3_SECRET_KEY: str
    
    # Nuvla resource references (for documentation)
    S3_CREDENTIAL: str = "credential/b27cdbd9-b1be-4851-a9b4-3823d12cca15"
    S3_INFRASTRUCTURE: str = "infrastructure-service/6fb84e06-ead3-4fda-9223-d6b387aff016"
    
    # =========================================================================
    # Output Configuration
    # =========================================================================
    OUTPUT_MODE: str = "stdout"  # stdout, webhook, kafka, file
    
    # Webhook output
    OUTPUT_WEBHOOK_URL: Optional[str] = None
    OUTPUT_WEBHOOK_TIMEOUT: int = 30
    
    # Kafka output
    OUTPUT_KAFKA_BROKERS: Optional[str] = None
    OUTPUT_KAFKA_TOPIC: str = "city_states"
    
    # File output
    OUTPUT_FILE_PATH: str = "/tmp/states"
    OUTPUT_FILE_FORMAT: str = "json"  # json, pickle
    
    # =========================================================================
    # Processing Configuration
    # =========================================================================
    ENABLE_PROCESSING: bool = True
    MAX_QUEUE_SIZE: int = 100
    WORKER_THREADS: int = 1
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global config instance
config = Config()

