# StateConsumer - Quick Start

**Simple example service for Nuvla/SkyStore integration**

## ⚡ Quick Start (3 Commands)

```bash
# 1. Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Run service
python3 main.py

# 3. Check downloaded files
ls -lh downloaded_states/
```

## 📋 Configuration

Create `.env` from example:

```bash
cp env.example .env
nano .env  # Add your credentials
```

Example configuration:

```bash
# Nuvla
NUVLA_KEY=credential/your-credential-id
NUVLA_SECRET=your-secret-key

# S3/SkyStore
S3_ACCESS_KEY=your-access-key
S3_SECRET_KEY=your-secret-key
S3_ENDPOINT=http://79.137.10.118:8002

# Output
OUTPUT_MODE=file
OUTPUT_FILE_PATH=./downloaded_states
```

## 🔍 What It Does

1. Connects to Nuvla (https://nuvla.io)
2. Subscribes to MQTT topic (test/topic)
3. Listens for state notifications
4. Downloads state files from SkyStore
5. Saves to `./downloaded_states/`

## 📁 Downloaded Files

Files are saved as:
```
downloaded_states/state_2025-12-02T10-36-20.json
```

## 🛑 Stop

Press `Ctrl+C`

## 📝 Customize

Edit `.env` to change:
- `OUTPUT_MODE` - where states go (file/stdout/webhook/kafka)
- `OUTPUT_FILE_PATH` - save location
- `LOG_LEVEL` - verbosity (DEBUG/INFO/WARNING/ERROR)

## 💡 For Programmers

This example demonstrates:
- Nuvla API authentication
- MQTT notification listening
- S3 file downloading with pre-signed URLs
- Background thread processing
- Multiple output strategies

See source code in `src/` for implementation details.
