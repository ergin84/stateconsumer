"""
S3 (SkyStore) Downloader

This module handles downloading state files from S3-compatible storage (SkyStore)
using boto3 and pre-signed URLs.
"""

import logging
from typing import Optional

import boto3
import requests
from botocore.client import Config

logger = logging.getLogger(__name__)


class S3Downloader:
    """
    S3/SkyStore file downloader
    
    Supports two download methods:
    1. Pre-signed URLs from Nuvla
    2. Direct S3 access using boto3
    """
    
    def __init__(
        self,
        s3_endpoint: str,
        s3_access_key: str,
        s3_secret_key: str,
        default_bucket: str = "data-catalogue"
    ):
        """
        Initialize S3 downloader
        
        Args:
            s3_endpoint: S3 endpoint URL (e.g., https://s3.example.com)
            s3_access_key: S3 access key ID
            s3_secret_key: S3 secret access key
            default_bucket: Default S3 bucket name
        """
        self.s3_endpoint = s3_endpoint
        self.s3_access_key = s3_access_key
        self.s3_secret_key = s3_secret_key
        self.default_bucket = default_bucket
        self.s3_client = None
        
    def connect(self) -> bool:
        """
        Connect to S3 service
        
        Returns:
            True if connection successful, False otherwise
        """
        if not all([self.s3_endpoint, self.s3_access_key, self.s3_secret_key]):
            logger.warning("S3 credentials not provided")
            return False
            
        try:
            self.s3_client = boto3.client(
                's3',
                endpoint_url=self.s3_endpoint,
                aws_access_key_id=self.s3_access_key,
                aws_secret_access_key=self.s3_secret_key,
                config=Config(signature_version='s3v4')
            )
            
            # Test connection by listing buckets
            self.s3_client.list_buckets()
            
            logger.debug("S3 client initialized")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to S3: {e}")
            return False
    
    def download_from_url(self, url: str, timeout: int = 30) -> Optional[bytes]:
        """
        Download file using pre-signed URL from Nuvla
        
        Args:
            url: Pre-signed URL from Nuvla notification
            timeout: Request timeout in seconds
            
        Returns:
            File content as bytes, or None if download fails
        """
        try:
            logger.debug("Downloading from pre-signed URL")
            
            # Make HTTP request to pre-signed URL
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            
            # Get content
            state_data = response.content
            
            logger.debug("Download complete: %d bytes", len(state_data))
            return state_data
            
        except requests.exceptions.Timeout:
            logger.error(f"❌ Download timeout after {timeout} seconds")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to download from URL: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error downloading from URL: {e}", exc_info=True)
            return None
    
    def download_from_s3(self, bucket: str, key: str) -> Optional[bytes]:
        """
        Download file directly from S3 using boto3
        
        Args:
            bucket: S3 bucket name (e.g., 'data-catalogue')
            key: Object key/name (e.g., 'stateFile8422151e')
            
        Returns:
            File content as bytes, or None if download fails
        """
        if not self.s3_client:
            logger.error("S3 client not connected")
            return None
            
        try:
            logger.info(f"📦 Downloading from S3: {bucket}/{key}")
            logger.debug(f"   Endpoint: {self.s3_endpoint}")
            
            # Get the object from S3
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            
            # Read binary stream
            state_data = response['Body'].read()
            file_size = len(state_data)
            
            logger.info(f"✅ Downloaded from S3: {file_size} bytes")
            return state_data
            
        except self.s3_client.exceptions.NoSuchKey:
            logger.error(f"❌ S3 object not found: {bucket}/{key}")
            return None
        except self.s3_client.exceptions.NoSuchBucket:
            logger.error(f"❌ S3 bucket not found: {bucket}")
            return None
        except Exception as e:
            logger.error(f"❌ Failed to download from S3: {e}", exc_info=True)
            logger.error(f"   Bucket: {bucket}, Key: {key}, Endpoint: {self.s3_endpoint}")
            return None
    
    def download(
        self,
        bucket: Optional[str] = None,
        key: Optional[str] = None,
        url: Optional[str] = None
    ) -> Optional[bytes]:
        """
        Download file using best available method
        
        Tries pre-signed URL first (if available), falls back to direct S3 access.
        
        Args:
            bucket: S3 bucket name (optional if url provided)
            key: S3 object key (optional if url provided)
            url: Pre-signed download URL (optional)
            
        Returns:
            File content as bytes, or None if download fails
        """
        # Try pre-signed URL first (preferred method)
        if url:
            logger.debug("Attempting download via pre-signed URL")
            content = self.download_from_url(url)
            if content:
                return content
            logger.warning("Pre-signed URL download failed, trying direct S3 access")
        
        # Fall back to direct S3 access
        if bucket and key:
            logger.debug("Attempting download via direct S3 access")
            return self.download_from_s3(bucket, key)
        
        logger.error("No valid download method available (need either URL or bucket+key)")
        return None
    
    def is_connected(self) -> bool:
        """Check if S3 client is connected"""
        return self.s3_client is not None

