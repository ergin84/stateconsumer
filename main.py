#!/usr/bin/env python3
"""
StateConsumer Service - Main Entry Point

Standalone service for consuming city states from Nuvla/SkyStore
"""

import os
import sys
import json
import logging
import signal
import time
from typing import Dict, Any

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.config import config
from src.state_consumer import StateConsumer

# Setup logging with immediate flush
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True
)
logger = logging.getLogger(__name__)

# Ensure stdout is unbuffered
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, 'reconfigure') else None


# Global state
service_state = {
    'consumer': None,
    'running': True,
    'states_processed': 0
}


def process_state(state: Dict[str, Any]):
    """
    Process received city state
    
    This function is called when a new state is downloaded from SkyStore.
    You can customize this to send the state wherever you need.
    """
    try:
        service_state['states_processed'] += 1
        
        # Extract basic info and log only if present
        info_parts = [f"State #{service_state['states_processed']}"]
        
        timestamp = state.get('timestamp')
        if timestamp:
            info_parts.append(f"timestamp={timestamp}")
        
        # Count entities
        if 'position_registry' in state:
            device_count = len(state['position_registry'])
            if device_count > 0:
                info_parts.append(f"devices={device_count}")
        
        if 'road_network' in state and 'nodes' in state['road_network']:
            node_count = len(state['road_network']['nodes'])
            if node_count > 0:
                info_parts.append(f"nodes={node_count}")
        
        logger.info(": ".join(info_parts))
        
        # Output based on configured mode
        output_state(state)
        
    except Exception as e:
        logger.error(f"Error processing state: {e}", exc_info=True)


def output_state(state: Dict[str, Any]):
    """Send state to configured output"""
    mode = config.OUTPUT_MODE.lower()
    
    if mode == "stdout":
        output_stdout(state)
    elif mode == "webhook":
        output_webhook(state)
    elif mode == "kafka":
        output_kafka(state)
    elif mode == "file":
        output_file(state)
    else:
        logger.warning(f"Unknown output mode: {mode}, using stdout")
        output_stdout(state)


def output_stdout(state: Dict[str, Any]):
    """Print state to stdout"""
    logger.info("Output: stdout")
    print(json.dumps(state, indent=2))


def output_webhook(state: Dict[str, Any]):
    """Send state to webhook"""
    if not config.OUTPUT_WEBHOOK_URL:
        logger.error("Webhook URL not configured")
        return
    
    try:
        import requests
        
        logger.info("Output: webhook -> %s", config.OUTPUT_WEBHOOK_URL)
        
        response = requests.post(
            config.OUTPUT_WEBHOOK_URL,
            json=state,
            timeout=config.OUTPUT_WEBHOOK_TIMEOUT,
            headers={'Content-Type': 'application/json'}
        )
        response.raise_for_status()
        
        logger.info("Webhook delivered (status: %d)", response.status_code)
        
    except Exception as e:
        logger.error("Failed to send webhook: %s", e)


def output_kafka(state: Dict[str, Any]):
    """Send state to Kafka"""
    if not config.OUTPUT_KAFKA_BROKERS:
        logger.error("Kafka brokers not configured")
        return
    
    try:
        from confluent_kafka import Producer
        
        logger.info("Output: kafka -> %s", config.OUTPUT_KAFKA_TOPIC)
        
        producer = Producer({
            'bootstrap.servers': config.OUTPUT_KAFKA_BROKERS,
            'client.id': config.SERVICE_NAME
        })
        
        # Send to Kafka
        producer.produce(
            config.OUTPUT_KAFKA_TOPIC,
            key=state.get('timestamp', 'unknown').encode('utf-8'),
            value=json.dumps(state).encode('utf-8')
        )
        producer.flush()
        
        logger.info("Published to Kafka successfully")
        
    except Exception as e:
        logger.error("Failed to send to Kafka: %s", e)


def output_file(state: Dict[str, Any]):
    """Save state to file"""
    try:
        import os
        from datetime import datetime
        
        # Create output directory
        os.makedirs(config.OUTPUT_FILE_PATH, exist_ok=True)
        
        # Generate filename
        timestamp = state.get('timestamp', datetime.now().isoformat())
        filename = f"state_{timestamp.replace(':', '-')}.json"
        filepath = os.path.join(config.OUTPUT_FILE_PATH, filename)
        
        # Write file
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        logger.info("Saved to: %s (%d bytes)", filepath, os.path.getsize(filepath))
        
    except Exception as e:
        logger.error("Failed to save file: %s", e)


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info("")
    logger.info("Received signal %d, shutting down...", signum)
    service_state['running'] = False
    
    if service_state['consumer']:
        service_state['consumer'].stop()
    
    sys.exit(0)


def main():
    """Main service entry point"""
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=" * 80)
    logger.info("StateConsumer Service v%s", config.SERVICE_VERSION)
    logger.info("=" * 80)
    logger.info("Output mode: %s", config.OUTPUT_MODE)
    
    # Validate configuration
    if not config.NUVLA_KEY or not config.NUVLA_SECRET:
        logger.error("Missing Nuvla credentials")
        return 1
    
    if not config.S3_ACCESS_KEY or not config.S3_SECRET_KEY:
        logger.error("Missing S3 credentials")
        return 1
    
    logger.info("Configuration validated")
    
    # Create state consumer
    logger.info("")
    logger.info("Initializing StateConsumer...")
    
    consumer = StateConsumer(
        # Nuvla configuration
        nuvla_endpoint=config.NUVLA_ENDPOINT,
        nuvla_key=config.NUVLA_KEY,
        nuvla_secret=config.NUVLA_SECRET,
        
        # MQTT configuration
        mqtt_broker=config.NUVLA_MQTT_BROKER,
        mqtt_port=config.NUVLA_MQTT_PORT,
        mqtt_topic=config.NUVLA_MQTT_TOPIC,
        
        # S3/SkyStore configuration
        s3_endpoint=config.S3_ENDPOINT,
        s3_bucket=config.S3_BUCKET,
        s3_access_key=config.S3_ACCESS_KEY,
        s3_secret_key=config.S3_SECRET_KEY
    )
    
    service_state['consumer'] = consumer
    
    # Connect to services
    logger.info("")
    logger.info("Connecting to services...")
    
    if not consumer.connect_nuvla():
        logger.error("Failed to connect to Nuvla")
        return 1
    
    if not consumer.connect_s3():
        logger.error("Failed to connect to S3/SkyStore")
        return 1
    
    logger.info("All connections established")
    
    # Start consuming
    logger.info("")
    logger.info("Starting state consumer...")
    consumer.start(process_state)
    
    logger.info("=" * 80)
    logger.info("SERVICE RUNNING - Listening for Nuvla notifications")
    logger.info("=" * 80)
    
    # Keep service running
    try:
        while service_state['running']:
            time.sleep(10)
            
            # Print statistics every 60 seconds
            if service_state['states_processed'] > 0 and int(time.time()) % 60 == 0:
                logger.info(f"📊 Stats: {consumer.notifications_received} notifications, "
                          f"{consumer.states_downloaded} states, "
                          f"{service_state['states_processed']} processed")
    
    except KeyboardInterrupt:
        logger.info("")
        logger.info("Keyboard interrupt received")
    
    finally:
        # Cleanup
        logger.info("")
        logger.info("Shutting down...")
        if consumer:
            consumer.stop()
        
        logger.info("=" * 80)
        logger.info("FINAL STATISTICS")
        logger.info("=" * 80)
        logger.info("Notifications received: %d", consumer.notifications_received)
        logger.info("States downloaded: %d", consumer.states_downloaded)
        logger.info("States processed: %d", service_state['states_processed'])
        logger.info("Download failures: %d", consumer.download_failures)
        logger.info("=" * 80)
        logger.info("Service stopped")
        logger.info("=" * 80)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

