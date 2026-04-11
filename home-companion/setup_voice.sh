#!/bin/bash
#
# Setup script for Fido Voice Bot (Go2 WebRTC Edition) on Jetson Orin NX
#
# This script installs all dependencies needed for the voice interface.
# The voice bot communicates with the Go2 robot via WebRTC (not system audio).
#
# Run this once on the Jetson before starting voice_bot.py
#
# Usage:
#   chmod +x setup_voice.sh
#   ./setup_voice.sh
#
# Or with Python 3.8 specifically:
#   ./setup_voice.sh /usr/bin/python3.8
#

set -e  # Exit on error

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Python executable (default: python3)
PYTHON_CMD="${1:-python3}"

echo -e "${GREEN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     FIDO VOICE BOT - JETSON SETUP (Go2 WebRTC Edition)        ║"
echo "║                                                               ║"
echo "║  Installing dependencies for Jetson Orin NX (Python 3.8)     ║"
echo "║  Go2 microphone/speaker accessed via WebRTC                  ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Step 1: Update system packages
echo -e "\n${YELLOW}[Step 1/5] Updating system packages...${NC}"
echo "This may take a few minutes on first run."
sudo apt-get update

# Step 2: Install development libraries and tools
echo -e "\n${YELLOW}[Step 2/5] Installing development libraries...${NC}"
echo "Installing: python dev headers, build tools, ffmpeg"

# Python development headers (needed for building C extensions)
sudo apt-get install -y ${PYTHON_CMD%-*}-dev build-essential

# FFmpeg (for audio format conversion - MP3 to WAV)
sudo apt-get install -y ffmpeg

# Git (if not already installed, for cloning go2_webrtc_connect)
sudo apt-get install -y git

# Step 3: Upgrade pip, setuptools, and wheel
echo -e "\n${YELLOW}[Step 3/5] Upgrading pip and build tools...${NC}"
${PYTHON_CMD} -m pip install --upgrade pip setuptools wheel

# Step 4: Install Python voice packages
echo -e "\n${YELLOW}[Step 4/5] Installing Python packages for voice...${NC}"
echo "Installing: openai, numpy, python-dotenv, pydub"

# Core voice packages
${PYTHON_CMD} -m pip install openai>=1.3.0
${PYTHON_CMD} -m pip install python-dotenv>=0.19.0
${PYTHON_CMD} -m pip install numpy>=1.21.0

# Audio processing (MP3/WAV conversion for Go2 AudioHub)
${PYTHON_CMD} -m pip install pydub>=0.25.1

# PyAudio is NOT needed - Go2 uses WebRTC, not system audio
# But we can optionally install it for testing
echo "Skipping PyAudio installation (not needed for WebRTC audio)"

# Step 5: Install go2_webrtc_connect library (if not already installed)
echo -e "\n${YELLOW}[Step 5/5] Checking go2_webrtc_connect...${NC}"

if ${PYTHON_CMD} -c "import go2_webrtc_driver" 2>/dev/null; then
    echo "✓ go2_webrtc_connect already installed"
else
    echo "go2_webrtc_connect not found"
    echo ""
    echo "To install, run one of:"
    echo "  # If you have the cloned repo:"
    echo "  cd /tmp/go2_webrtc_connect"
    echo "  ${PYTHON_CMD} -m pip install -e .[audio]"
    echo ""
    echo "  # Or with git:"
    echo "  git clone https://github.com/Unitree/go2_webrtc_connect.git"
    echo "  cd go2_webrtc_connect"
    echo "  ${PYTHON_CMD} -m pip install -e .[audio]"
fi

# Final verification
echo -e "\n${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                    SETUP COMPLETE!                            ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"

echo -e "\n${YELLOW}Verification:${NC}"

# Check Python version
PYTHON_VERSION=$(${PYTHON_CMD} --version 2>&1)
echo "✓ Python: $PYTHON_VERSION"

# Check installed packages
${PYTHON_CMD} -c "import openai; print('✓ OpenAI API:', openai.__version__)" 2>/dev/null || echo "⚠ OpenAI not found"
${PYTHON_CMD} -c "import numpy; print('✓ NumPy:', numpy.__version__)" 2>/dev/null || echo "⚠ NumPy not found"
${PYTHON_CMD} -c "import dotenv; print('✓ python-dotenv')" 2>/dev/null || echo "⚠ python-dotenv not found"
${PYTHON_CMD} -c "import pydub; print('✓ pydub')" 2>/dev/null || echo "⚠ pydub not found"
${PYTHON_CMD} -c "import go2_webrtc_driver; print('✓ go2_webrtc_connect')" 2>/dev/null || echo "⚠ go2_webrtc_connect not found (install separately)"

# Check system tools
echo ""
ffmpeg -version 2>&1 | head -1 && echo "✓ ffmpeg installed" || echo "⚠ ffmpeg not found"

echo -e "\n${YELLOW}Next Steps:${NC}"
echo "1. Ensure go2_webrtc_connect is installed:"
echo "   ${PYTHON_CMD} -c 'import go2_webrtc_driver'"
echo ""
echo "2. Create .env file with your API key:"
echo "   cat > .env << EOF"
echo "   OPENAI_API_KEY=sk-your-key-here"
echo "   GO2_IP=192.168.123.161"
echo "   DOG_NAME=Fido"
echo "   EOF"
echo ""
echo "3. Test the connection:"
echo "   ${PYTHON_CMD} voice_config.py"
echo ""
echo "4. Start the voice bot:"
echo "   ${PYTHON_CMD} voice_bot.py"
echo ""
echo "5. For debug output:"
echo "   DEBUG_MODE=true ${PYTHON_CMD} voice_bot.py"
echo ""

echo -e "\n${YELLOW}Network Configuration:${NC}"
echo "Ensure your Jetson is on the same network as the Go2:"
echo "  - Jetson IP: 192.168.123.18 (or your configured IP)"
echo "  - Go2 main board: 192.168.123.161"
echo ""
echo "To check network:"
echo "  ifconfig    # Check Jetson IP"
echo "  ping 192.168.123.161  # Test Go2 connectivity"
echo ""

echo -e "\n${YELLOW}Troubleshooting:${NC}"
echo "If go2_webrtc_connect install fails:"
echo "  1. Clone the repo: git clone https://github.com/Unitree/go2_webrtc_connect.git"
echo "  2. Install: cd go2_webrtc_connect && ${PYTHON_CMD} -m pip install -e .[audio]"
echo ""
echo "If WebRTC connection fails:"
echo "  1. Check Go2 is powered on: ping 192.168.123.161"
echo "  2. Check network connectivity: ping from Jetson to Go2"
echo "  3. Try setting GO2_IP in .env to match your network"
echo ""
echo "If audio playback fails:"
echo "  1. Check Go2 speaker volume via Go2 app"
echo "  2. Test with: DEBUG_MODE=true ${PYTHON_CMD} voice_bot.py"
echo ""

echo -e "${GREEN}Setup completed successfully!${NC}"
