#!/bin/bash
# ============================================================================
# deploy_to_jetson.sh
# Deploys the Fido repo to the Jetson Orin NX on the Go2 EDU Plus
#
# Usage (from WSL2, inside the repo root):
#   chmod +x deploy_to_jetson.sh
#   ./deploy_to_jetson.sh
#
# Prerequisites:
#   - Ethernet cable connected to the Go2
#   - Your PC's ethernet set to 192.168.123.x subnet (e.g., 192.168.123.100)
#   - sshpass installed:  sudo apt install sshpass
# ============================================================================

set -e

# --- Jetson connection details ---
JETSON_IP="192.168.123.18"
JETSON_USER="unitree"
JETSON_PASS="123"
REMOTE_DIR="/home/unitree/fido"

# --- Colors for output ---
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { echo -e "${GREEN}[OK]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!!]${NC} $1"; }
fail()  { echo -e "${RED}[FAIL]${NC} $1"; exit 1; }

# --- Preflight checks ---
echo ""
echo "========================================="
echo "  Fido Deploy: WSL2 -> Jetson Orin NX"
echo "========================================="
echo ""

# Check sshpass is installed
if ! command -v sshpass &> /dev/null; then
    warn "sshpass not found. Installing it now..."
    sudo apt update && sudo apt install -y sshpass
fi

# Skip ping check (WSL2 can't ping 192.168.123.x due to Hyper-V networking,
# but rsync/ssh still work fine through the Windows network stack)
echo "Connecting to Jetson at $JETSON_IP (skipping ping, using SSH test instead)..."

# SSH shorthand
SSH_CMD="sshpass -p $JETSON_PASS ssh -o StrictHostKeyChecking=no $JETSON_USER@$JETSON_IP"
SCP_CMD="sshpass -p $JETSON_PASS scp -o StrictHostKeyChecking=no"
RSYNC_PASS="sshpass -p $JETSON_PASS"

# Test SSH connection
echo "Testing SSH connection..."
if $SSH_CMD "echo 'SSH OK'" &> /dev/null; then
    info "SSH connection successful"
else
    fail "SSH connection failed. Check credentials (unitree / 123)."
fi

# --- Step 1: Create remote directory ---
echo ""
echo "--- Step 1: Setting up remote directory ---"
$SSH_CMD "mkdir -p $REMOTE_DIR"
info "Created $REMOTE_DIR on Jetson"

# --- Step 2: Sync the repo (excluding virtualenv, pycache, git) ---
echo ""
echo "--- Step 2: Syncing repo files to Jetson ---"
echo "This may take a minute for the first sync (audio files are large)..."

$RSYNC_PASS rsync -avz --progress \
    -e "ssh -o StrictHostKeyChecking=no" \
    --exclude='dogbot/' \
    --exclude='venv/' \
    --exclude='.venv/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.git/' \
    --exclude='.DS_Store' \
    --exclude='Thumbs.db' \
    ./ "$JETSON_USER@$JETSON_IP:$REMOTE_DIR/"

info "All files synced to $REMOTE_DIR"

# --- Step 3: Set up Python virtual environment and install dependencies ---
echo ""
echo "--- Step 3: Setting up Python environment on Jetson ---"

$SSH_CMD << 'REMOTE_SCRIPT'
cd /home/unitree/fido

# Check Python version
PYTHON_CMD=""
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "[FAIL] No Python found on Jetson!"
    exit 1
fi

echo "Using $PYTHON_CMD (version: $($PYTHON_CMD --version 2>&1))"

# Create virtualenv if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv venv || {
        echo "[!!] venv module not available, trying pip install virtualenv..."
        $PYTHON_CMD -m pip install virtualenv
        $PYTHON_CMD -m virtualenv venv
    }
fi

# Activate and install requirements
source venv/bin/activate
echo "Installing Python dependencies..."

if [ -f "office-companion/requirements.txt" ]; then
    pip install --upgrade pip
    pip install -r office-companion/requirements.txt
    echo "[OK] Office companion dependencies installed"
else
    echo "[!!] No requirements.txt found in office-companion/"
fi

echo ""
echo "[OK] Python environment ready"
deactivate
REMOTE_SCRIPT

info "Python environment configured on Jetson"

# --- Step 4: Verify deployment ---
echo ""
echo "--- Step 4: Verifying deployment ---"

$SSH_CMD << 'VERIFY_SCRIPT'
cd /home/unitree/fido
echo ""
echo "Files deployed to Jetson:"
echo "-------------------------"
find . -maxdepth 3 -not -path './venv/*' -not -path './__pycache__/*' -not -name '*.pyc' | sort | head -60
echo ""
echo "Disk usage:"
du -sh . --exclude=venv 2>/dev/null || du -sh .
echo ""

# Check if .env exists for office-companion
if [ -f "office-companion/.env" ]; then
    echo "[OK] .env file present in office-companion/"
else
    echo "[!!] No .env file in office-companion/ -- you'll need to create one before running the bot"
    echo "     Copy .env.example and fill in your API keys:"
    echo "     cp office-companion/.env.example office-companion/.env"
    echo "     nano office-companion/.env"
fi
VERIFY_SCRIPT

# --- Done ---
echo ""
echo "========================================="
echo "  Deployment complete!"
echo "========================================="
echo ""
echo "To SSH into the Jetson and run the bot:"
echo ""
echo "  sshpass -p 123 ssh unitree@$JETSON_IP"
echo "  cd fido/office-companion"
echo "  source ../venv/bin/activate"
echo "  python bot.py"
echo ""
echo "To re-deploy after code changes, just run this script again."
echo "rsync only transfers changed files, so it'll be fast."
echo ""
