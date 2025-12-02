"""
MQTT Data Consumer for Nuvla notifications

This module handles MQTT connections to Nuvla and receives
notifications about new data records in the data catalogue.
"""

import json
import queue
import logging
from typing import Optional
from pprint import pprint

import paho.mqtt.client as mqtt
from nuvla.api import Api as Nuvla
from nuvla.api.models import CimiResource

logger = logging.getLogger(__name__)


class MQTTDataConsumer:
    """
    MQTT client for receiving Nuvla data catalogue notifications
    
    This consumer listens to a specific MQTT topic and receives notifications
    when new data records are created in the Nuvla data catalogue.
    """
    
    def __init__(self, nuvla: Nuvla, topic: str, host: str, port: int):
        """
        Initialize MQTT consumer
        
        Args:
            nuvla: Authenticated Nuvla API client
            topic: MQTT topic to subscribe to
            host: MQTT broker hostname
            port: MQTT broker port
        """
        self.nuvla: Nuvla = nuvla
        self.topic: str = topic
        self.host = host
        self.port = port

        self.mqtt_client: mqtt.Client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_message = self.on_message

        # Queue for storing received notifications
        self.link_queue: queue.Queue = queue.Queue()
        
        logger.info(f"MQTT consumer initialized for topic: {topic}")

    def on_connect(self, cli, userdata, flags, rc, properties=None):
        """Callback when connected to MQTT broker"""
        if rc == 0:
            self.mqtt_client.subscribe(self.topic)
            logger.debug("MQTT broker connected, subscribed to: %s", self.topic)
        else:
            logger.error("MQTT connection failed (code: %d)", rc)

    def _get_data_record_from_message(self, message) -> Optional[CimiResource]:
        """
        Extract data record from MQTT message
        
        Args:
            message: MQTT message
            
        Returns:
            CimiResource data record or None
        """
        try:
            payload = json.loads(message.payload.decode())
            
            dr_id: str = payload.get("resource_uri", None)
            if not dr_id or "api/data-record" not in dr_id:
                logger.warning("No valid resource URI in message")
                return None

            # Remove 'api/' prefix for Nuvla API call
            dr_id = dr_id.replace("api/", "")
            logger.debug(f"Fetching data record: {dr_id}")
            
            return self.nuvla.get(dr_id)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode MQTT message: {e}")
            return None
        except Exception as e:
            logger.error(f"Error fetching data record: {e}")
            return None

    def on_message(self, cli, userdata, message):
        """
        Callback when MQTT message is received
        
        Processes the message to extract:
        - Data record information
        - Data object (S3 file) information
        - Download link (pre-signed URL)
        """
        try:
            # Get data record from Nuvla
            data_record = self._get_data_record_from_message(message)
            if not data_record or not data_record.data:
                logger.warning("Invalid or empty data record")
                return

            # Extract data object ID
            data_object_id: str = data_record.data.get("data-object", None)
            if not data_object_id:
                logger.warning("⚠️  No data object in data record")
                return

            logger.debug("Processing data object: %s", data_object_id)
            
            # Fetch data object details
            data_object = self.nuvla.get(data_object_id)
            
            # Get download link (pre-signed URL)
            download_link = self.nuvla.operation(data_object, "download").data

            # Package all information
            notification_data = {
                "data-record": data_record.data,
                "data-object": data_object.data,
                "link": download_link
            }
            
            # Queue notification for processing
            self.link_queue.put(notification_data)
            logger.debug("Notification queued (queue size: %d)", self.link_queue.qsize())

        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}", exc_info=True)

    def listen(self):
        """
        Start listening to MQTT broker
        
        Connects to the broker and starts the event loop in a background thread.
        Messages will be queued in link_queue for processing.
        """
        try:
            self.mqtt_client.connect(self.host, self.port)
            self.mqtt_client.loop_start()
            logger.debug("MQTT listener started")
        except Exception as e:
            logger.error("Failed to start MQTT listener: %s", e)
            raise
    
    def stop(self):
        """Stop MQTT listener"""
        try:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            logger.info("MQTT listener stopped")
        except Exception as e:
            logger.error(f"Error stopping MQTT listener: {e}")

