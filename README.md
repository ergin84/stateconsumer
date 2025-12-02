# StateConsumer Service

**Standalone Nuvla/SkyStore State Consumer - Example Implementation**

This is a simple, standalone service that demonstrates how to:
- Connect to Nuvla platform
- Listen for MQTT notifications
- Download state files from SkyStore (S3)
- Process and save states locally

**Purpose:** Example code for other programmers to understand the Nuvla/SkyStore integration pattern.

## 📁 Structure

```
stateconsumer/
├── src/                         # Source code
│   ├── mqtt_consumer.py         # MQTT listener for Nuvla
│   ├── s3_downloader.py         # S3/SkyStore file downloader
│   ├── state_consumer.py        # Main orchestrator
│   └── config.py                # Configuration management
├── main.py                      # Service entry point
├── run.sh                       # Quick run script
├── requirements.txt             # Python dependencies
├── .env                         # Configuration with credentials (example)
├── .gitignore                   # Git ignore rules
└── downloaded_states/           # Downloaded state files
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd services/stateconsumer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configuration

Create `.env` file from the example:

```bash
cp env.example .env
nano .env  # Fill in your actual credentials
```

Required credentials:
- Nuvla API key and secret
- S3/SkyStore access key and secret
- MQTT broker address
- S3 endpoint URL

### 3. Run

```bash
source venv/bin/activate
python3 main.py
```

Or use the run script:

```bash
./run.sh
```

## 📤 Output Modes

Change `OUTPUT_MODE` in `.env`:

### File (Default - Saves to Disk)
```bash
OUTPUT_MODE=file
OUTPUT_FILE_PATH=./downloaded_states
```
Files saved as: `downloaded_states/state_TIMESTAMP.json`

### Console (Print to stdout)
```bash
OUTPUT_MODE=stdout
```
States printed to console

### Webhook (POST to HTTP)
```bash
OUTPUT_MODE=webhook
OUTPUT_WEBHOOK_URL=http://localhost:8080/api/states
```

### Kafka (Publish to Topic)
```bash
OUTPUT_MODE=kafka
OUTPUT_KAFKA_BROKERS=localhost:9092
OUTPUT_KAFKA_TOPIC=city_states
```

## 🔍 What You'll See

```
================================================================================
🚀 STARTING STATECONSUMER SERVICE
================================================================================
✅ Authenticated with Nuvla successfully
✅ MQTT consumer listening on 91.134.104.104:1883
✅ Connected to S3 at http://79.137.10.118:8002
✅ SERVICE RUNNING
================================================================================

📨 Received Nuvla notification #1
📦 Bucket: data-catalogue
📄 Object: map_data_20251202T103620Z.json
🔗 Download URL: http://91.134.11.99:8002/data-catalogue/...
✅ Downloaded from URL: 897 bytes
📤 Output: File → ./downloaded_states/state_2025-12-02T10-36-20.json
✅ Saved to file (897 bytes)
```

## 📂 Check Downloaded Files

```bash
# List files
ls -lh downloaded_states/

# View a file
cat downloaded_states/state_*.json | jq .

# Count files
ls downloaded_states/ | wc -l
```

## 🔧 Configuration

Edit `.env` file:

```bash
# Service
LOG_LEVEL=INFO          # DEBUG, INFO, WARNING, ERROR

# Output
OUTPUT_MODE=file        # file, stdout, webhook, kafka
OUTPUT_FILE_PATH=./downloaded_states
```

## 📚 Code Structure

### `src/mqtt_consumer.py`
- Connects to Nuvla MQTT broker
- Subscribes to data catalogue notifications
- Queues notifications for processing

### `src/s3_downloader.py`
- Downloads files from SkyStore (S3)
- Supports pre-signed URLs and direct S3 access
- Handles authentication

### `src/state_consumer.py`
- Main orchestrator
- Authenticates with Nuvla
- Coordinates MQTT and S3 components
- Processes states in background thread

### `main.py`
- Service entry point
- Configures output modes
- Runs infinite loop
- Handles graceful shutdown

## 🛑 Stop Service

Press `Ctrl+C` for graceful shutdown

## 💡 Use Cases

This example shows how to:
1. Authenticate with Nuvla API
2. Listen to MQTT notifications
3. Download files from S3-compatible storage
4. Process data in background threads
5. Handle different output modes
6. Implement graceful shutdown

## 📝 For Other Programmers

Key concepts demonstrated:
- Nuvla API authentication
- MQTT pub/sub pattern
- S3 pre-signed URLs
- Background thread processing
- Configuration management with Pydantic
- Multiple output strategies

## 🔗 Links

- Nuvla Platform: https://nuvla.io
- Nuvla API Docs: https://docs.nuvla.io
- SkyStore: S3-compatible object storage

## 📞 Questions?

This is example code. Adapt it for your needs:
- Change output modes
- Add custom processing logic
- Integrate with your services
- Modify error handling
