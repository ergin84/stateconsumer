# Credentials Setup

## 📝 Configuration Files

### `env.example` - Template with Placeholders
Template file with placeholder values. Use this to create your `.env` file.

### `.env` - Your Actual Credentials
Contains your real credentials. **This file is git-ignored** for security.

## 🔧 Setup

```bash
# Copy example to .env
cp env.example .env

# Edit with your credentials
nano .env
```

## 🔑 Required Credentials

### Nuvla API
- `NUVLA_KEY` - Your Nuvla credential ID (format: `credential/xxx-xxx-xxx`)
- `NUVLA_SECRET` - Your Nuvla API secret

### S3/SkyStore
- `S3_ACCESS_KEY` - Your S3 access key
- `S3_SECRET_KEY` - Your S3 secret key
- `S3_ENDPOINT` - SkyStore endpoint URL

### MQTT
- `NUVLA_MQTT_BROKER` - MQTT broker IP/hostname
- `NUVLA_MQTT_PORT` - MQTT port (usually 1883)
- `NUVLA_MQTT_TOPIC` - Topic to subscribe to

## 🔒 Security

- ✅ `.env` is in `.gitignore` (won't be committed)
- ✅ `env.example` has placeholders only
- ✅ Documentation uses placeholders
- ✅ Actual credentials only in `.env` file

## 💡 For This Example

The included `.env` file contains working test credentials for demonstration purposes.

**For your own use:**
1. Get your own Nuvla credentials from https://nuvla.io
2. Get S3 credentials from your SkyStore admin
3. Update `.env` with your credentials
4. Keep `.env` secure and never commit it

## 🎯 Best Practices

1. **Development:** Use `.env` file (git-ignored)
2. **Production:** Use environment variables or secrets management
3. **Sharing code:** Only share `env.example` with placeholders
4. **Rotating:** Update `.env` when credentials change

