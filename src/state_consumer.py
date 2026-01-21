"""
State Consumer - Main orchestrator for Nuvla/SkyStore state consumption

This module coordinates:
- Nuvla authentication and MQTT listening
- State file downloading from SkyStore
- State parsing and callback execution
"""

import json
import queue
import logging
import threading
from typing import Optional, Callable, Dict, Any

from nuvla.api import Api as Nuvla

from .mqtt_consumer import MQTTDataConsumer
from .s3_downloader import S3Downloader

logger = logging.getLogger(__name__)


class StateConsumer:
    """
    Complete state consumption pipeline for Nuvla/SkyStore
    
    Workflow:
    1. Authenticate with Nuvla
    2. Connect to MQTT broker for notifications
    3. Connect to S3/SkyStore for downloads
    4. Listen for new state notifications
    5. Download and parse state files
    6. Execute callback with parsed state
    """
    
    def __init__(
        self,
        # Nuvla configuration
        nuvla_endpoint: str,
        nuvla_key: str,
        nuvla_secret: str,
        
        # MQTT configuration
        mqtt_broker: str,
        mqtt_port: int,
        mqtt_topic: str,
        
        # S3/SkyStore configuration
        s3_endpoint: str,
        s3_bucket: str,
        s3_access_key: str,
        s3_secret_key: str
    ):
        """
        Initialize state consumer
        
        Args:
            nuvla_endpoint: Nuvla API endpoint URL
            nuvla_key: Nuvla API key
            nuvla_secret: Nuvla API secret
            mqtt_broker: MQTT broker hostname
            mqtt_port: MQTT broker port
            mqtt_topic: MQTT topic to subscribe to
            s3_endpoint: S3 endpoint URL
            s3_bucket: S3 bucket name
            s3_access_key: S3 access key
            s3_secret_key: S3 secret key
        """
        # Configuration
        self.nuvla_endpoint = nuvla_endpoint
        self.nuvla_key = nuvla_key
        self.nuvla_secret = nuvla_secret
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.mqtt_topic = mqtt_topic
        self.s3_endpoint = s3_endpoint
        self.s3_bucket = s3_bucket
        self.s3_access_key = s3_access_key
        self.s3_secret_key = s3_secret_key
        
        # Components
        self.nuvla: Optional[Nuvla] = None
        self.mqtt_consumer: Optional[MQTTDataConsumer] = None
        self.s3_downloader: Optional[S3Downloader] = None
        
        # State
        self._is_running = False
        self._processing_thread: Optional[threading.Thread] = None
        
        # Statistics
        self.notifications_received = 0
        self.states_downloaded = 0
        self.download_failures = 0
        
    def connect_nuvla(self) -> bool:
        """
        Connect to Nuvla platform and authenticate
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            logger.info("Connecting to Nuvla: %s", self.nuvla_endpoint)
            
            self.nuvla = Nuvla(endpoint=self.nuvla_endpoint, insecure=False)
            
            # Authenticate with API key
            resp = self.nuvla.login_apikey(self.nuvla_key, self.nuvla_secret)
            if not resp or resp.status_code != 201:
                logger.error("Nuvla authentication failed")
                return False
                
            logger.info("Nuvla: Connected")
            
            # Setup MQTT consumer
            self.mqtt_consumer = MQTTDataConsumer(
                nuvla=self.nuvla,
                topic=self.mqtt_topic,
                host=self.mqtt_broker,
                port=self.mqtt_port
            )
            
            # Start MQTT listener
            self.mqtt_consumer.listen()
            logger.info("MQTT: Connected to %s:%d (topic: %s)", 
                       self.mqtt_broker, self.mqtt_port, self.mqtt_topic)
            
            return True
            
        except ImportError as e:
            logger.error(f"Failed to import Nuvla dependencies: {e}")
            logger.error("   Install with: pip install nuvla-api")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to Nuvla: {e}", exc_info=True)
            return False
    
    def connect_s3(self) -> bool:
        """
        Connect to S3/SkyStore for state downloads
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            logger.info("Connecting to S3/SkyStore: %s", self.s3_endpoint)
            
            self.s3_downloader = S3Downloader(
                s3_endpoint=self.s3_endpoint,
                s3_access_key=self.s3_access_key,
                s3_secret_key=self.s3_secret_key,
                default_bucket=self.s3_bucket
            )
            
            if self.s3_downloader.connect():
                logger.info("S3/SkyStore: Connected")
                return True
            else:
                logger.error("S3/SkyStore connection failed")
                return False
                
        except Exception as e:
            logger.error(f"Failed to initialize S3 downloader: {e}", exc_info=True)
            return False
    
    def start(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Start consuming state updates
        
        Args:
            callback: Function to call when new state is received.
                     Should accept state dictionary as argument.
                     Can be async or sync function.
        """
        if self._is_running:
            logger.warning("State consumer already running")
            return
        
        if not self.mqtt_consumer:
            logger.error("MQTT consumer not initialized. Call connect_nuvla() first.")
            return
        
        if not self.s3_downloader:
            logger.error("S3 downloader not initialized. Call connect_s3() first.")
            return
            
            logger.debug("Starting state consumer thread...")
        self._is_running = True
        
        # Start processing in background thread
        self._processing_thread = threading.Thread(
            target=self._process_loop,
            args=(callback,),
            daemon=True,
            name="StateConsumerThread"
        )
        self._processing_thread.start()
        logger.debug("State consumer thread started")
    
    def _process_loop(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Main processing loop - reads from MQTT queue and processes states
        
        Args:
            callback: Function to call with parsed state
        """
        logger.info("State consumer processing loop started")
        
        while self._is_running:
            try:
                # Wait for notification from MQTT queue (1 second timeout)
                try:
                    notification_data = self.mqtt_consumer.link_queue.get(timeout=1.0)
                    
                    self.notifications_received += 1
                    
                    # Extract S3 information from notification
                    bucket, object_key, download_url = self._extract_download_info(notification_data)
                    
                    if not bucket or not object_key:
                        logger.warning("Missing S3 info - bucket: %s, object: %s", bucket, object_key)
                        self.download_failures += 1
                        continue
                    
                    logger.info("Notification #%d: bucket=%s, object=%s", 
                               self.notifications_received, bucket, object_key)
                    logger.info("Download URL: %s", download_url if download_url else "not available")
                    
                    # Download state file
                    state_content = self.s3_downloader.download(
                        bucket=bucket,
                        key=object_key,
                        url=download_url
                    )
                    
                    if not state_content:
                        logger.error("Download failed")
                        self.download_failures += 1
                        continue
                    
                    # Parse state content (JSON format expected)
                    try:
                        state = json.loads(state_content.decode('utf-8'))
                        self.states_downloaded += 1
                        logger.info("Downloaded: %d bytes", len(state_content))
                    except (json.JSONDecodeError, UnicodeDecodeError) as e:
                        logger.warning("Invalid JSON format: %s", e)
                        logger.debug("Content preview: %s", state_content[:200])
                        self.download_failures += 1
                        continue
                    
                    # Extract metadata from notification and add to state
                    # Tags are typically in data-record or data-object
                    data_record = notification_data.get("data-record", {})
                    data_object = notification_data.get("data-object", {})
                    
                    # Add tags if present (check both data-record and data-object, and both "tag" and "tags" fields)
                    tags = (data_record.get("tags") or data_record.get("tag") or 
                            data_object.get("tags") or data_object.get("tag"))
                    if tags:
                        state["tag"] = tags
                        logger.info("Tags extracted: %s", tags)
                    else:
                        logger.debug("No tags found in notification (checked data-record and data-object)")
                    
                    # Execute callback with state
                    try:
                        # Check if callback is async
                        import asyncio
                        import inspect
                        
                        if inspect.iscoroutinefunction(callback):
                            # Async callback - run in new event loop
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                            loop.run_until_complete(callback(state))
                            loop.close()
                        else:
                            # Sync callback - call directly
                            callback(state)
                        
                        logger.info("State processed successfully")
                        logger.info("")
                    except Exception as e:
                        logger.error(f"❌ Error executing callback: {e}", exc_info=True)
                        
                except queue.Empty:
                    # No messages in queue, continue
                    continue
                except Exception as e:
                    logger.error(f"Error processing notification: {e}", exc_info=True)
                    self.download_failures += 1
                    
            except Exception as e:
                if self._is_running:
                    logger.error(f"Error in processing loop: {e}", exc_info=True)
                    
        logger.info("State consumer processing loop stopped")
    
    def _extract_download_info(self, notification_data: Dict) -> tuple:
        """
        Extract download information from Nuvla notification
        
        Args:
            notification_data: Notification data from MQTT consumer
            
        Returns:
            Tuple of (bucket, object_key, download_url)
        """
        try:
            # Extract data object info
            data_object = notification_data.get("data-object", {})
            bucket = data_object.get("bucket", self.s3_bucket)
            object_key = data_object.get("object", data_object.get("name", ""))
            
            # Extract download link
            link_data = notification_data.get("link", {})
            download_url = link_data.get("uri", "")
            
            return bucket, object_key, download_url
            
        except Exception as e:
            logger.error(f"Failed to extract download info: {e}", exc_info=True)
            return None, None, None
    
    def stop(self):
        """Stop state consumer"""
        if not self._is_running:
            logger.warning("State consumer not running")
            return
            
        logger.info("Stopping state consumer...")
        self._is_running = False
        
        # Stop MQTT consumer
        if self.mqtt_consumer:
            self.mqtt_consumer.stop()
        
        # Wait for processing thread to finish
        if self._processing_thread and self._processing_thread.is_alive():
            self._processing_thread.join(timeout=2)
        
        logger.info("State consumer stopped")
        logger.info("Statistics: notifications=%d, downloaded=%d, failures=%d",
                   self.notifications_received, self.states_downloaded, self.download_failures)
    
    @property
    def is_running(self) -> bool:
        """Check if consumer is running"""
        return self._is_running
    
    @property
    def is_connected(self) -> bool:
        """Check if all connections are established"""
        return (
            self.nuvla is not None and
            self.mqtt_consumer is not None and
            self.s3_downloader is not None and
            self.s3_downloader.is_connected()
        )

