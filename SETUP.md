# StateConsumer - Setup Guide

## 📋 Prerequisites

- Python 3.8+
- pip
- Internet access to Nuvla and SkyStore

## 🚀 Installation

### Step 1: Create Virtual Environment

```bash
cd services/stateconsumer
python3 -m venv venv
source venv/bin/activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

Expected packages:
- `paho-mqtt` - MQTT client
- `boto3` - S3 client
- `nuvla-api` - Nuvla platform SDK
- `requests` - HTTP client
- `pydantic` - Configuration management
- `confluent-kafka` - Kafka output (optional)

### Step 3: Configure

Create `.env` file from example:

```bash
cp env.example .env
nano .env  # Add your Nuvla and S3 credentials
```

## 🎯 Configuration File (.env)

The `.env` file contains all configuration:

```bash
# Service
SERVICE_NAME=stateconsumer
LOG_LEVEL=INFO

# Nuvla
NUVLA_KEY=credential/your-credential-id
NUVLA_SECRET=your-secret-key

# MQTT
NUVLA_MQTT_BROKER=91.134.104.104
NUVLA_MQTT_PORT=1883

# S3/SkyStore
S3_ACCESS_KEY=your-access-key
S3_SECRET_KEY=your-secret-key
S3_ENDPOINT=http://79.137.10.118:8002

# Output
OUTPUT_MODE=file
OUTPUT_FILE_PATH=./downloaded_states
```

**Security Note:**
- `.gitignore` prevents committing `.env` file
- Keep credentials secure
- For production, use environment variables or secrets management

## 🔒 Security Note

For production deployments:
1. Don't commit `.env` to git (already in `.gitignore`)
2. Use environment variables
3. Use secrets management (Vault, K8s Secrets, etc.)
4. Rotate credentials regularly

## ✅ Verify Installation

```bash
# Test imports
python3 -c "from src.state_consumer import StateConsumer; print('✅ OK')"

# Check dependencies
pip list | grep -E "paho-mqtt|boto3|nuvla-api"
```

## 🚀 Run

```bash
source venv/bin/activate
python3 main.py
```

Or use the run script:

```bash
./run.sh
```

## 📂 File Structure After Setup

```
stateconsumer/
├── venv/                        ← Virtual environment (created)
├── .env                         ← Configuration (pre-configured)
├── .gitignore                   ← Git ignore rules
├── downloaded_states/           ← Downloaded files (created)
├── src/                         ← Source code
├── main.py                      ← Entry point
├── run.sh                       ← Run script
├── requirements.txt             ← Dependencies
├── README.md                    ← Main documentation
├── QUICKSTART.md                ← This file
└── SETUP.md                     ← Setup guide
```

## 🎉 That's It!

The service is ready to run. It will:
- Connect to Nuvla and SkyStore
- Listen for state notifications
- Download and save states to `./downloaded_states/`
- Run in infinite loop until stopped

Simple and clean! 🚀

