# Integration Guide: Using StateConsumer in Your Project

This guide explains how to integrate the `StateConsumer` class into your own Python project to consume city states from Nuvla/SkyStore.

## Overview

The `StateConsumer` class handles:
- Nuvla authentication
- MQTT connection for receiving notifications
- S3/SkyStore connection for downloading state files
- Automatic state parsing and callback execution

You don't need to copy `main.py` - you only need to import and use the `StateConsumer` class from the `src` module.

## Quick Start

### 1. Add StateConsumer to Your Project

**Option A: Copy the `src` directory**
```bash
# Copy the entire src directory to your project
cp -r /path/to/stateconsumer/src /path/to/your/project/
```

**Option B: Add as a submodule or dependency**
```bash
# If using git submodules
git submodule add <stateconsumer-repo-url> stateconsumer

# Or install dependencies from requirements.txt
pip install -r stateconsumer/requirements.txt
```

### 2. Import and Use

```python
import sys
import os
from typing import Dict, Any

# Add src to path if you copied it to your project
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.state_consumer import StateConsumer

# Your callback function - called when a new state is received
def my_state_handler(state: Dict[str, Any]):
    """
    This function is called automatically when a new state is downloaded.
    
    Args:
        state: Dictionary containing the city state data
    """
    print(f"Received state with timestamp: {state.get('timestamp')}")
    
    # Process the state data
    if 'position_registry' in state:
        devices = state['position_registry']
        print(f"Found {len(devices)} devices")
    
    if 'road_network' in state:
        nodes = state['road_network'].get('nodes', [])
        print(f"Found {len(nodes)} road network nodes")
    
    # Do whatever you need with the state...
    # Save to database, send to API, process data, etc.

# Initialize the consumer
consumer = StateConsumer(
    # Nuvla configuration
    nuvla_endpoint="https://nuvla.io",
    nuvla_key="your-nuvla-key",
    nuvla_secret="your-nuvla-secret",
    
    # MQTT configuration
    mqtt_broker="91.134.104.104",
    mqtt_port=1883,
    mqtt_topic="test/topic",
    
    # S3/SkyStore configuration
    s3_endpoint="http://79.137.10.118:8002",
    s3_bucket="data-catalogue",
    s3_access_key="your-s3-access-key",
    s3_secret_key="your-s3-secret-key"
)

# Connect to services
if not consumer.connect_nuvla():
    print("Failed to connect to Nuvla")
    exit(1)

if not consumer.connect_s3():
    print("Failed to connect to S3/SkyStore")
    exit(1)

# Start consuming states (this runs in a background thread)
consumer.start(my_state_handler)

# Keep your program running
# The consumer will call my_state_handler() automatically when states arrive
import time
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    consumer.stop()
```

## Complete Example

Here's a complete example showing how to integrate StateConsumer into your application:

```python
#!/usr/bin/env python3
"""
Example: Using StateConsumer in your application
"""

import sys
import os
import logging
import time
from typing import Dict, Any

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.state_consumer import StateConsumer

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MyApplication:
    """Your application that uses StateConsumer"""
    
    def __init__(self):
        self.states_received = 0
        self.consumer = None
    
    def process_state(self, state: Dict[str, Any]):
        """
        Callback function called when a new state is received.
        
        This is where you implement your business logic.
        """
        self.states_received += 1
        logger.info(f"Processing state #{self.states_received}")
        
        # Extract information
        timestamp = state.get('timestamp', 'unknown')
        logger.info(f"State timestamp: {timestamp}")
        
        # Process position registry
        if 'position_registry' in state:
            devices = state['position_registry']
            logger.info(f"Found {len(devices)} devices")
            
            # Example: Process each device
            for device_id, device_data in devices.items():
                # Your processing logic here
                pass
        
        # Process road network
        if 'road_network' in state:
            road_network = state['road_network']
            nodes = road_network.get('nodes', [])
            edges = road_network.get('edges', [])
            logger.info(f"Road network: {len(nodes)} nodes, {len(edges)} edges")
        
        # Save to your database, send to API, etc.
        # self.save_to_database(state)
        # self.send_to_api(state)
    
    def start(self):
        """Initialize and start the consumer"""
        # Create consumer instance
        self.consumer = StateConsumer(
            nuvla_endpoint=os.getenv('NUVLA_ENDPOINT', 'https://nuvla.io'),
            nuvla_key=os.getenv('NUVLA_KEY'),
            nuvla_secret=os.getenv('NUVLA_SECRET'),
            mqtt_broker=os.getenv('NUVLA_MQTT_BROKER', '91.134.104.104'),
            mqtt_port=int(os.getenv('NUVLA_MQTT_PORT', '1883')),
            mqtt_topic=os.getenv('NUVLA_MQTT_TOPIC', 'test/topic'),
            s3_endpoint=os.getenv('S3_ENDPOINT', 'http://79.137.10.118:8002'),
            s3_bucket=os.getenv('S3_BUCKET', 'data-catalogue'),
            s3_access_key=os.getenv('S3_ACCESS_KEY'),
            s3_secret_key=os.getenv('S3_SECRET_KEY')
        )
        
        # Connect to services
        logger.info("Connecting to Nuvla...")
        if not self.consumer.connect_nuvla():
            logger.error("Failed to connect to Nuvla")
            return False
        
        logger.info("Connecting to S3/SkyStore...")
        if not self.consumer.connect_s3():
            logger.error("Failed to connect to S3/SkyStore")
            return False
        
        # Start consuming (runs in background thread)
        logger.info("Starting state consumer...")
        self.consumer.start(self.process_state)
        
        logger.info("Application started - waiting for states...")
        return True
    
    def stop(self):
        """Stop the consumer"""
        if self.consumer:
            logger.info("Stopping consumer...")
            self.consumer.stop()
            logger.info(f"Total states received: {self.states_received}")
    
    def run(self):
        """Main application loop"""
        if not self.start():
            return
        
        try:
            # Your main application logic here
            # The consumer runs in a background thread
            while True:
                time.sleep(1)
                
                # Print statistics periodically
                if self.consumer.notifications_received > 0:
                    logger.info(
                        f"Stats: {self.consumer.notifications_received} notifications, "
                        f"{self.consumer.states_downloaded} downloaded, "
                        f"{self.states_received} processed"
                    )
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            self.stop()


if __name__ == "__main__":
    app = MyApplication()
    app.run()
```

## API Reference

### StateConsumer Class

#### Constructor

```python
StateConsumer(
    nuvla_endpoint: str,
    nuvla_key: str,
    nuvla_secret: str,
    mqtt_broker: str,
    mqtt_port: int,
    mqtt_topic: str,
    s3_endpoint: str,
    s3_bucket: str,
    s3_access_key: str,
    s3_secret_key: str
)
```

#### Methods

**`connect_nuvla() -> bool`**
- Connects to Nuvla and authenticates
- Sets up MQTT consumer
- Returns `True` on success, `False` on failure

**`connect_s3() -> bool`**
- Connects to S3/SkyStore
- Returns `True` on success, `False` on failure

**`start(callback: Callable[[Dict[str, Any]], None])`**
- Starts consuming states in a background thread
- `callback`: Function called when a new state is received
- The callback receives the state dictionary as argument

**`stop()`**
- Stops the consumer gracefully
- Closes MQTT connections
- Stops the processing thread

#### Properties

**`notifications_received: int`**
- Number of MQTT notifications received

**`states_downloaded: int`**
- Number of states successfully downloaded

**`download_failures: int`**
- Number of download failures

**`is_running: bool`**
- Whether the consumer is currently running

**`is_connected: bool`**
- Whether all connections are established

## State Data Structure

The callback function receives a dictionary with the following structure:

```python
{
    "timestamp": "2025-12-04T14:19:01.375081",
    "position_registry": {
        "device-id-1": {
            # Device position data
        },
        "device-id-2": {
            # Device position data
        }
    },
    "road_network": {
        "nodes": [
            # Road network nodes
        ],
        "edges": [
            # Road network edges
        ]
    },
    # ... other state data
}
```

## Configuration

You can configure the consumer using environment variables or by passing values directly:

```python
import os

consumer = StateConsumer(
    nuvla_endpoint=os.getenv('NUVLA_ENDPOINT', 'https://nuvla.io'),
    nuvla_key=os.getenv('NUVLA_KEY'),
    nuvla_secret=os.getenv('NUVLA_SECRET'),
    # ... etc
)
```

## Error Handling

The consumer handles errors internally and logs them. Your callback function should handle its own errors:

```python
def my_state_handler(state: Dict[str, Any]):
    try:
        # Your processing logic
        process_data(state)
    except Exception as e:
        logger.error(f"Error processing state: {e}", exc_info=True)
```

## Threading

The `StateConsumer` runs in a background thread. Your callback function can be:
- **Synchronous**: Regular function (called directly)
- **Asynchronous**: Coroutine function (automatically handled)

```python
# Synchronous callback
def sync_handler(state: Dict[str, Any]):
    process_state(state)

# Asynchronous callback
async def async_handler(state: Dict[str, Any]):
    await process_state_async(state)

consumer.start(sync_handler)  # or async_handler
```

## Dependencies

Make sure you have the required dependencies installed:

```bash
pip install nuvla-api paho-mqtt boto3
```

Or install from the requirements.txt:
```bash
pip install -r requirements.txt
```

## Notes

- The consumer runs in a daemon thread, so it won't prevent your program from exiting
- States are processed sequentially (one at a time)
- The consumer automatically handles reconnection if connections drop
- Statistics are available via the consumer's properties

## Troubleshooting

**Connection fails:**
- Check your credentials are correct
- Verify network connectivity to Nuvla and S3 endpoints
- Check firewall settings

**No states received:**
- Verify MQTT topic is correct
- Check that notifications are being sent to the topic
- Look at `notifications_received` vs `states_downloaded` to see where it fails

**Callback not called:**
- Ensure `start()` was called after `connect_nuvla()` and `connect_s3()`
- Check logs for download failures
- Verify the state file format is valid JSON







