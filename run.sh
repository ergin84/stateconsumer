#!/bin/bash
# =============================================================================
# StateConsumer Service - Run Script
# =============================================================================
# Quick script to run the StateConsumer service locally
#
# Usage: ./run.sh
# =============================================================================

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo -e "${BLUE}================================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================================================${NC}"
}

print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }

# =============================================================================
# Main
# =============================================================================

print_header "STATECONSUMER SERVICE RUNNER"
echo ""

# Check if .env exists
if [ ! -f ".env" ] && [ ! -f "env.example" ]; then
    print_error ".env file not found"
    echo ""
    print_info "Please create .env file with your credentials:"
    echo "  cp env.example .env"
    echo "  # Edit .env with your actual S3 credentials"
    echo ""
    exit 1
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 not found"
    exit 1
fi

print_success "Python 3 found"

# Check dependencies
print_info "Checking dependencies..."

python3 -c "
import sys
missing = []
try:
    import paho.mqtt.client
except ImportError:
    missing.append('paho-mqtt')
try:
    import boto3
except ImportError:
    missing.append('boto3')
try:
    from nuvla.api import Api
except ImportError:
    missing.append('nuvla-api')
try:
    import requests
except ImportError:
    missing.append('requests')

if missing:
    print('Missing: ' + ', '.join(missing))
    sys.exit(1)
" 2>/dev/null

if [ $? -ne 0 ]; then
    print_warning "Missing dependencies detected"
    echo ""
    print_info "Installing dependencies..."
    pip3 install -r requirements.txt
    echo ""
fi

print_success "All dependencies available"
echo ""

# Load environment (if .env exists)
if [ -f ".env" ]; then
    print_info "Loading environment from .env"
    export $(cat .env | grep -v '^#' | xargs)
elif [ -f "env.example" ]; then
    print_warning "Using env.example (S3 credentials may not work)"
    export $(cat env.example | grep -v '^#' | xargs)
fi

# Check critical env vars
if [ -z "$NUVLA_KEY" ] || [ -z "$NUVLA_SECRET" ]; then
    print_error "Missing NUVLA_KEY or NUVLA_SECRET"
    exit 1
fi

if [ -z "$S3_ACCESS_KEY" ] || [ -z "$S3_SECRET_KEY" ]; then
    print_warning "S3 credentials not set (downloads may fail)"
fi

# Run service
print_header "STARTING SERVICE"
echo ""

print_info "Configuration:"
echo "  Nuvla: $NUVLA_ENDPOINT"
echo "  MQTT Broker: $NUVLA_MQTT_BROKER:$NUVLA_MQTT_PORT"
echo "  S3 Endpoint: $S3_ENDPOINT"
echo "  Output Mode: $OUTPUT_MODE"
echo ""

print_success "Launching StateConsumer..."
echo ""

# Run main.py
python3 main.py

