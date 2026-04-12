# Fido Voice Bot - Quick Start Guide

Get your voice interface up and running in 5 minutes.

## Pre-Flight Checklist

- [ ] Jetson Orin NX with Unitree Go2 EDU Plus
- [ ] Microphone connected to Jetson
- [ ] Speaker connected to Jetson
- [ ] Ethernet connection to robot
- [ ] OpenAI API key (get one at https://platform.openai.com)

## Installation (5 minutes)

### 1. Install Dependencies

```bash
cd ~/robot-dog/home-companion/

# Make setup script executable
chmod +x setup_voice.sh

# Run installation
./setup_voice.sh

# Or manually:
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3.8-dev ffmpeg alsa-utils
pip install openai python-dotenv numpy==1.21.0 pyaudio
```

### 2. Configure OpenAI API Key

```bash
# Edit the .env file in the parent directory
cd ../
nano .env
```

Add this line:
```
OPENAI_API_KEY=sk-your-api-key-here
DOG_NAME=Fido
```

Save with `Ctrl+X`, then `Y`, then `Enter`

### 3. Test Audio Setup

```bash
# List your audio devices
python voice_module.py list-devices

# You'll see output like:
# [0] Built-in Audio
# [1] USB Microphone
# [2] HDMI Audio

# Note the index numbers. If your microphone is at index 1:
# Edit voice_config.py and set:
# MICROPHONE_DEVICE_INDEX = 1
```

### 4. Start the Voice Bot

```bash
python voice_bot.py
```

You should see:
```
════════════════════════════════════════════════════════════════════
🐕 FIDO VOICE BOT - HOME COMPANION
════════════════════════════════════════════════════════════════════
Debug Mode: false
Wake Word Detection: true

Starting voice bot... (Ctrl+C to stop)

✓ Voice configuration validated successfully

───────────────────────────────────────────────────────────────────
Session #1 - Waiting for user input...
───────────────────────────────────────────────────────────────────
🎤 Listening for wake word ('Fido' or 'Hey Fido')...
```

### 5. Talk to Fido!

When you see "Listening for wake word", say:
```
"Hey Fido, what's the time?"
"Fido, tell me a joke"
"Hey Fido, hello!"
```

Fido will respond with speech through your speaker!

## Troubleshooting

### No audio input/output

```bash
# Test audio devices
alsamixer                    # Check volume levels
arecord -l                   # List recording devices
speaker-test -t sine -f 440 -l 1  # Test speaker

# Update voice_config.py with correct device indices
```

### "ModuleNotFoundError: No module named 'pyaudio'"

```bash
# Install from system
sudo apt-get install python3-pyaudio

# Or try pip
pip install --user --no-cache-dir pyaudio
```

### "OPENAI_API_KEY not set"

1. Check your .env file has OPENAI_API_KEY
2. Make sure you're running from the right directory
3. Test: `echo $OPENAI_API_KEY`

### Fido not hearing wake word

1. Adjust sensitivity in voice_config.py:
   ```python
   VOICE_THRESHOLD_DB = -50  # More sensitive
   # or
   VOICE_THRESHOLD_DB = -30  # Less sensitive
   ```

2. Test with debug mode:
   ```bash
   DEBUG_MODE=true python voice_module.py test-record
   ```

3. Watch the audio levels and adjust threshold

## Quick Commands to Try

```
Hey Fido, hello
Fido, what's your name?
Fido, help
Fido, tell me a joke
Fido, do a trick
Fido, what time is it?
Fido, sit!        (if robot connected)
Fido, stand up!   (if robot connected)
```

## File Structure

```
home-companion/
├── voice_bot.py                 ← Main entry point (run this!)
├── voice_config.py              ← Edit for customization
├── voice_module.py              ← Audio I/O and APIs
├── voice_commands.py            ← Command routing
├── voice_robot_integration.py   ← Robot control (optional)
├── setup_voice.sh               ← Installation script
├── requirements_voice.txt       ← Python dependencies
├── VOICE_README.md              ← Full documentation
└── VOICE_QUICK_START.md         ← This file
```

## Running in Background

To keep Fido listening in the background:

```bash
# Run with nohup (survives terminal close)
nohup python voice_bot.py > voice_bot.log 2>&1 &

# Or with tmux
tmux new-session -d -s fido 'python voice_bot.py'

# Check logs
tail -f voice_bot.log

# Stop bot
tmux kill-session -t fido
```

## Running as System Service

Create `/etc/systemd/system/fido-voice.service`:

```ini
[Unit]
Description=Fido Voice Bot Home Companion
After=network.target

[Service]
Type=simple
User=nvidia
WorkingDirectory=/home/nvidia/robot-dog/home-companion
ExecStart=/usr/bin/python3.8 voice_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl enable fido-voice.service
sudo systemctl start fido-voice.service
sudo systemctl status fido-voice.service
```

## Cost Estimates

Per 100 voice interactions:
- Whisper (STT): ~$2.00
- GPT-4 (Responses): ~$3.00
- TTS: ~$1.50
- **Total: ~$6.50 per 100 interactions**

Expected monthly cost with daily use:
- 10 commands/day = ~$20/month
- 50 commands/day = ~$100/month

Optimize costs by enabling only needed features:

```python
# voice_config.py
ENABLE_WAKE_WORD_DETECTION = True   # Lightweight, no cost
ENABLE_PERSONALITY_RESPONSE = False  # Disable GPT-4 to save money
```

## Next Steps

1. **Customize Fido's Personality** - Edit `DOG_PERSONALITY` in voice_config.py
2. **Add Custom Commands** - Edit `_handle_*` functions in voice_commands.py
3. **Connect Robot Actions** - Use voice_robot_integration.py for physical commands
4. **Set Up Slack Integration** - Combine with Slack bot for remote control

## Help & Support

- **Full Docs:** See VOICE_README.md
- **Config Reference:** See voice_config.py (heavily commented)
- **OpenAI Docs:** https://platform.openai.com/docs
- **Unitree Go2:** https://github.com/unitreerobotics/unitree_sdk2_python

---

**You're all set! Say "Hey Fido" and enjoy your voice-controlled robot dog!**
