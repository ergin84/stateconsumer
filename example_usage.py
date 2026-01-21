#!/usr/bin/env python3
"""
Minimal example: How to use StateConsumer in your code

This shows the simplest way to integrate StateConsumer into your project.
"""

import sys
import os
import time
from typing import Dict, Any

# Add src to path (adjust if your project structure is different)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.state_consumer import StateConsumer


def my_state_callback(state: Dict[str, Any]):
    """
    This function is called automatically when a new state arrives.
    
    Implement your business logic here:
    - Save to database
    - Send to API
    - Process data
    - etc.
    """
    print(f"✅ Received state: {state.get('timestamp', 'unknown')}")
    
    # Example: Count devices
    if 'position_registry' in state:
        device_count = len(state['position_registry'])
        print(f"   Devices: {device_count}")
    
    # Example: Count road network nodes
    if 'road_network' in state and 'nodes' in state['road_network']:
        node_count = len(state['road_network']['nodes'])
        print(f"   Road nodes: {node_count}")


# Step 1: Create consumer instance
consumer = StateConsumer(
    # Nuvla credentials
    nuvla_endpoint="https://nuvla.io",
    nuvla_key="your-nuvla-key-here",
    nuvla_secret="your-nuvla-secret-here",
    
    # MQTT broker settings
    mqtt_broker="91.134.104.104",
    mqtt_port=1883,
    mqtt_topic="test/topic",
    
    # S3/SkyStore settings
    s3_endpoint="http://79.137.10.118:8002",
    s3_bucket="data-catalogue",
    s3_access_key="your-s3-access-key",
    s3_secret_key="your-s3-secret-key"
)

# Step 2: Connect to services
print("Connecting to Nuvla...")
if not consumer.connect_nuvla():
    print("❌ Failed to connect to Nuvla")
    exit(1)

print("Connecting to S3...")
if not consumer.connect_s3():
    print("❌ Failed to connect to S3")
    exit(1)

# Step 3: Start consuming (runs in background thread)
print("Starting consumer...")
consumer.start(my_state_callback)

print("✅ Consumer running! Waiting for states...")
print("   (Press Ctrl+C to stop)")

# Step 4: Keep your program running
# The consumer will automatically call my_state_callback() when states arrive
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nStopping...")
    consumer.stop()
    print(f"Statistics:")
    print(f"  Notifications: {consumer.notifications_received}")
    print(f"  Downloaded: {consumer.states_downloaded}")
    print(f"  Failures: {consumer.download_failures}")







