#!/bin/bash
# ============================================================================
# deploy_to_jetson.sh
# Deploys the Fido repo to the Jetson Orin NX on the Go2 EDU Plus
#
# Usage (from WSL2, inside the repo root):
#   chmod +x deploy_to_jetson.sh
#   JETSON_IP=192.168.2.207 ./deploy_to_jetson.sh           # over house WiFi
#   ./deploy_to_jetson.sh                                    # over ethernet (192.168.123.18)
#   ./deploy_to_jetson.sh --quick   # skip pip install (just sync files)
#
# Prerequisites:
#   - Jetson reachable (house WiFi, or ethernet with your PC on 192.168.123.x)
#   - sshpass installed:  sudo apt install sshpass  (or an SSH key on the Jetson)
#   - Node 18+ to build the portal (skipped with a warning if npm is missing)
# ============================================================================

set -e

# --- Jetson connection details ---
JETSON_IP="${JETSON_IP:-192.168.123.18}"
JETSON_USER="${JETSON_USER:-unitree}"
JETSON_PASS="${JETSON_PASS:-}"   # empty = SSH key auth (recommended, see home-companion/DEPLOY.md)
REMOTE_DIR="/home/unitree/fido"

QUICK_MODE=false
if [ "$1" = "--quick" ]; then
    QUICK_MODE=true
fi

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

# SSH shorthand: key auth by default; sshpass only if JETSON_PASS is set
if [ -n "$JETSON_PASS" ]; then
    if ! command -v sshpass &> /dev/null; then
        warn "sshpass not found. Installing it now..."
        sudo apt update && sudo apt install -y sshpass
    fi
    SSH_CMD="sshpass -p $JETSON_PASS ssh -o StrictHostKeyChecking=accept-new $JETSON_USER@$JETSON_IP"
    RSYNC_PASS="sshpass -p $JETSON_PASS"
else
    SSH_CMD="ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new $JETSON_USER@$JETSON_IP"
    RSYNC_PASS=""
fi

# Test SSH connection
echo "Testing SSH connection to Jetson at $JETSON_IP..."
if $SSH_CMD "echo 'SSH OK'" &> /dev/null; then
    info "SSH connection successful"
else
    fail "SSH to $JETSON_IP failed. Is the Go2 on? Set up key auth once: ssh-copy-id $JETSON_USER@$JETSON_IP"
fi

# --- Step 0: Build the React portal locally (Node isn't needed on the Jetson) ---
echo ""
echo "--- Step 0: Building portal ---"
if command -v npm &> /dev/null; then
    (cd home-companion/portal && npm ci --silent && npm run build) || fail "Portal build failed"
    info "Portal built to home-companion/portal/dist"
else
    warn "npm not found; skipping portal build (daemon will fall back to the legacy PWA)"
fi

# --- Step 1: Create remote directories ---
echo ""
echo "--- Step 1: Setting up remote directories ---"
$SSH_CMD "mkdir -p $REMOTE_DIR/media $REMOTE_DIR/home-companion/static"
info "Created directories on Jetson"

# --- Step 2: Sync the repo ---
echo ""
echo "--- Step 2: Syncing repo files to Jetson ---"
echo "First sync may be slow (audio files). Subsequent syncs are fast (rsync delta)."

$RSYNC_PASS rsync -avz --progress \
    -e "ssh -o StrictHostKeyChecking=accept-new" \
    --exclude='dogbot/' \
    --exclude='node_modules/' \
    --exclude='venv/' \
    --exclude='.venv/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.git/' \
    --exclude='.DS_Store' \
    --exclude='Thumbs.db' \
    --exclude='~$*' \
    --exclude='*.docx' \
    --exclude='*.pdf' \
    --exclude='/*.html' \
    --exclude='docs/' \
    ./ "$JETSON_USER@$JETSON_IP:$REMOTE_DIR/"

info "All files synced to $REMOTE_DIR"

# --- Step 3: Python environment & dependencies ---
echo ""
if [ "$QUICK_MODE" = true ]; then
    echo "--- Step 3: SKIPPED (--quick mode) ---"
else
    echo "--- Step 3: Setting up Python environment on Jetson ---"

    $SSH_CMD << 'REMOTE_SCRIPT'
cd /home/unitree/fido

# Find Python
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

# Create virtualenv if missing
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv venv || {
        echo "[!!] venv module not available, trying pip install virtualenv..."
        $PYTHON_CMD -m pip install virtualenv
        $PYTHON_CMD -m virtualenv venv
    }
fi

source venv/bin/activate
pip install --upgrade pip

# Install home-companion requirements
if [ -f "home-companion/requirements.txt" ]; then
    echo "Installing home-companion dependencies..."
    pip install -r home-companion/requirements.txt
    echo "[OK] Home companion dependencies installed"
fi

# Check the WebRTC SDK version the daemon is written against
python - <<'PY'
try:
    from importlib.metadata import version
    v = version("unitree_webrtc_connect")
    print("[OK] unitree_webrtc_connect", v) if v == "2.3.0" else print("[!!] unitree_webrtc_connect", v, "(expected 2.3.0)")
except Exception as e:
    print("[!!] unitree_webrtc_connect not installed:", e)
PY

echo ""
echo "[OK] Python environment ready"
deactivate
REMOTE_SCRIPT

    info "Python environment configured on Jetson"
fi

# --- Step 4: Verify deployment ---
echo ""
echo "--- Step 4: Verifying deployment ---"

$SSH_CMD << 'VERIFY_SCRIPT'
cd /home/unitree/fido
echo ""
echo "Project structure on Jetson:"
echo "----------------------------"
echo ""
echo "home-companion/:"
ls -la home-companion/ 2>/dev/null | grep -v __pycache__ | tail -20
echo ""
echo "home-companion/static/:"
ls -la home-companion/static/ 2>/dev/null
echo ""
echo "media/:"
ls -lh media/ 2>/dev/null
echo ""
echo "Disk usage (excluding venv):"
du -sh . --exclude=venv 2>/dev/null || du -sh .
VERIFY_SCRIPT

# --- Done ---
echo ""
echo "========================================="
echo "  Deployment complete!"
echo "========================================="
echo ""
echo "Restart the daemon (systemd unit: home-companion/deploy/fido-web.service):"
echo ""
echo "  ssh $JETSON_USER@$JETSON_IP 'sudo systemctl restart fido-web'"
echo ""
echo "Then open http://$JETSON_IP:8080 (or http://fido.local:8080) on the iPad."
echo ""
echo "Quick deploy (skip pip install):"
echo "  ./deploy_to_jetson.sh --quick"
echo ""
