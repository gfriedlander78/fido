# Voice Command Interface - Integration & Deployment Guide

## For Greg: What You Need to Know

This guide will help you get the voice system running on your Jetson.

---

## Pre-Flight Checklist

Before starting, make sure:
- [ ] Jetson Orin NX is powered on and connected to WiFi
- [ ] Go2 robot is powered on and connected to the same WiFi network
- [ ] You have an OpenAI API key (from https://platform.openai.com/api-keys)
- [ ] Jetson has internet access (for API calls)

---

## Step 1: Network Setup

### Find Your IP Addresses
```bash
# On the Jetson, find its IP
ifconfig
# Look for inet address in eth0 or wlan0 - should be 192.168.x.x

# Test connection to Go2
ping 192.168.123.161
# Should get responses - if not, check WiFi network
```

### Update Go2 IP (if needed)
If your network doesn't use 192.168.123.161 for the Go2:
1. Open Go2 mobile app
2. Find the robot's IP address
3. Edit `.env` file:
   ```
   GO2_IP=192.168.x.x  # Put actual IP here
   ```

---

## Step 2: Install Dependencies

### Option A: Automatic Installation (Recommended)
```bash
cd /path/to/robot\ dog/home-companion/
chmod +x setup_voice.sh
./setup_voice.sh
# Follow the prompts - will take 5-10 minutes
```

### Option B: Manual Installation
```bash
# Update system
sudo apt-get update

# Install required system packages
sudo apt-get install -y python3.8-dev build-essential ffmpeg git

# Install go2_webrtc_connect (if not already installed)
cd /tmp
git clone https://github.com/Unitree/go2_webrtc_connect.git
cd go2_webrtc_connect
pip install -e ".[audio]"

# Install voice packages
cd /path/to/robot\ dog/home-companion/
pip install -r requirements_voice.txt
```

---

## Step 3: Configure API Keys

### Create .env File
```bash
cd /path/to/robot\ dog/home-companion/
cat > .env << 'EOF'
# OpenAI API key (get from https://platform.openai.com/api-keys)
OPENAI_API_KEY=sk-your-actual-key-here

# Robot configuration
GO2_IP=192.168.123.161
DOG_NAME=Fido

# Optional: Enable debug logging
DEBUG_MODE=false
EOF
```

### Get Your OpenAI API Key
1. Go to https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Copy the key (starts with `sk-`)
4. Paste into the .env file above

---

## Step 4: Test Each Component

### Test Configuration
```bash
python3 voice_config.py
# Should output configuration settings and say "✓ Voice configuration validated successfully"
```

### Test Go2 Connection
Create a test file `test_go2_connection.py`:
```python
import asyncio
from voice_module import connect_to_go2

async def test():
    try:
        conn = await connect_to_go2()
        print("✓ Connected to Go2!")
    except Exception as e:
        print(f"✗ Connection failed: {e}")

asyncio.run(test())
```

Run it:
```bash
python3 test_go2_connection.py
```

### Test OpenAI APIs
```bash
# Test Whisper (speech-to-text)
python3 << 'EOF'
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

audio_file = open("/path/to/an/audio.wav", "rb")
transcript = client.audio.transcriptions.create(
    model="whisper-1",
    file=audio_file,
)
print("Whisper works! Transcription:", transcript.text)
EOF

# Test TTS (text-to-speech)
python3 << 'EOF'
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

speech = client.audio.speech.create(
    model="tts-1",
    voice="nova",
    input="Hello, I'm Fido!",
)
print("TTS works! Generated audio:", len(speech.content), "bytes")
EOF
```

### Test Command Routing
```bash
python3 << 'EOF'
import asyncio
from voice_commands import CommandRouter

async def test():
    router = CommandRouter()

    test_commands = [
        "hello",
        "tell me a joke",
        "what time is it",
        "do a backflip",
    ]

    for cmd in test_commands:
        response, sport_id = await router.route_command(cmd)
        print(f"Command: {cmd}")
        print(f"Response: {response}")
        if sport_id:
            print(f"Sport ID: {sport_id}")
        print()

asyncio.run(test())
EOF
```

---

## Step 5: Start the Voice Bot

### First Time Run (with Debug Output)
```bash
DEBUG_MODE=true python3 voice_bot.py
```

**Expected Output:**
```
Starting Fido Voice Bot (Go2 WebRTC Edition)
Press Ctrl+C to stop
Initializing Fido voice bot...
✓ Voice configuration validated successfully
Connecting to Go2 at 192.168.123.161 via LocalSTA...
✓ WebRTC connection established successfully
✓ Bot initialized successfully

================================================================================
  Fido Voice Bot Ready!
  Listening for wake words: fido, hey fido
================================================================================

--- Listening Cycle 1 ---
```

The bot is now listening for the wake word "fido" or "hey fido".

### Test Wake Word Detection
Speak clearly to your Go2 robot:
- "Hey Fido, what time is it?"
- "Fido, tell me a joke"
- "Fido, say hello"

The robot should:
1. Record your speech
2. Transcribe it using Whisper
3. Detect the wake word
4. Process your command
5. Generate a response
6. Speak the response through its speaker

---

## Step 6: Running in Background

To keep the voice bot running even after you close the terminal:

### Using Screen
```bash
# Start a new screen session
screen -S fido_voice

# Run the bot
python3 voice_bot.py

# Detach: Press Ctrl+A then D
# Reattach later: screen -r fido_voice
# List sessions: screen -ls
```

### Using Nohup
```bash
# Run in background
nohup python3 voice_bot.py > fido_voice.log 2>&1 &

# Check logs
tail -f fido_voice.log

# Stop it
pkill -f voice_bot.py
```

### Using Systemd Service (Advanced)
Create `/etc/systemd/system/fido-voice.service`:
```ini
[Unit]
Description=Fido Voice Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/path/to/robot dog/home-companion
Environment="OPENAI_API_KEY=sk-your-key"
Environment="GO2_IP=192.168.123.161"
ExecStart=/usr/bin/python3 /path/to/robot dog/home-companion/voice_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable fido-voice.service
sudo systemctl start fido-voice.service

# Check status
sudo systemctl status fido-voice.service

# View logs
sudo journalctl -u fido-voice.service -f
```

---

## Troubleshooting

### "No module named 'go2_webrtc_driver'"
**Problem:** go2_webrtc_connect not installed

**Solution:**
```bash
cd /tmp/go2_webrtc_connect
pip install -e ".[audio]"
```

### "WebRTC connection failed"
**Problem:** Can't connect to Go2

**Checklist:**
1. Is Go2 powered on? (Check if lights are on)
2. Is Go2 on same WiFi network? (Check Go2 app)
3. Correct IP address? (Check in voice_config.py or .env)
4. Network connectivity?
   ```bash
   ping 192.168.123.161
   ```

**Solution:**
- Restart Go2 robot
- Restart Jetson
- Update GO2_IP in .env to correct address

### "OPENAI_API_KEY not set"
**Problem:** API key not found

**Solution:**
1. Create .env file in the home-companion directory
2. Add line: `OPENAI_API_KEY=sk-your-key-here`
3. Verify key is correct (starts with `sk-`)
4. Verify .env is in correct directory: `pwd` should show home-companion path

### "Whisper API timeout"
**Problem:** Takes too long to transcribe

**Likely Cause:** Network latency

**Solution:**
- Check internet connection: `ping google.com`
- Reduce audio length: Speak shorter commands
- Increase timeout in voice_config.py: `OPENAI_API_TIMEOUT = 60`

### "No audio recorded"
**Problem:** Microphone not picking up speech

**Causes & Solutions:**
1. Go2 microphone disabled in app → Re-enable in Go2 app
2. Jetson volume too low → Increase in Go2 app
3. Speaking too quietly → Speak louder or closer
4. Adjust sensitivity in voice_config.py: `ENERGY_THRESHOLD = 200` (lower = more sensitive)

### "Audio plays but too fast/slow"
**Problem:** TTS playback speed wrong

**Solution:**
Edit voice_config.py:
```python
OPENAI_TTS_SPEED = 1.0  # Change to 0.8 (slower) or 1.2 (faster)
```

---

## Command Reference

### Built-in Commands
These work without GPT-4 (faster, no API cost):
```
"hello"                          → Random greeting
"hi"                             → Random greeting
"hey"                            → Random greeting

"tell me a joke"                 → Random joke
"funny"                          → Random joke
"make me laugh"                  → Random joke

"what time is it"                → Current time
"what's the time"                → Current time
"time"                           → Current time

"sit"                            → Fido sits (sport ID 1009)
"dance"                          → Fido dances (sport ID 1022)
"do a backflip"                  → Backflip (sport ID 1044)
"do a frontflip"                 → Frontflip (sport ID 1030)
"stand up"                       → Stand (sport ID 1004)
"stretch"                        → Stretch (sport ID 1017)
"say hello"                      → Wave (sport ID 1016)
```

### Custom Questions
Anything else uses GPT-4:
```
"how are you?"
"what's your favorite toy?"
"tell me something interesting"
"can you help me with homework?"
"what's the weather like?"
```

---

## Performance Tips

### Reduce Latency
1. **Use shorter commands**: Less transcription time
2. **Reduce audio delay**: Edit voice_config.py:
   ```python
   SILENCE_THRESHOLD_SECONDS = 0.8  # Stop recording sooner
   ```

### Reduce API Costs
1. **Use built-in commands**: They don't call GPT-4
2. **Disable personality responses**: Set in voice_config.py:
   ```python
   ENABLE_PERSONALITY_RESPONSE = False
   ```
3. **Cache common responses**: (future feature)

### Use Less Internet Bandwidth
1. **Shorter TTS responses**: GPT-4 will give shorter answers
2. **Lower audio quality**: Not currently configurable

---

## Advanced Configuration

### Customize Dog Personality
Edit voice_config.py:
```python
DOG_NAME = "Max"  # Change dog's name
DOG_PERSONALITY = "a lazy golden retriever who loves naps"  # Change personality
DOG_MAX_RESPONSE_LENGTH = 150  # Shorter responses
```

### Customize Wake Words
Edit voice_config.py:
```python
WAKE_WORDS = ["max", "hey max", "max listen"]
```

### Disable Wake Word Detection
Edit voice_config.py:
```python
ENABLE_WAKE_WORD_DETECTION = False  # Record and process everything
```

### Change TTS Voice
Edit voice_config.py:
```python
OPENAI_VOICE = "alloy"  # Options: alloy, echo, fable, nova, onyx, shimmer
```

---

## Monitoring & Logs

### Enable Debug Logging
```bash
DEBUG_MODE=true python3 voice_bot.py
```

### Save Logs to File
```bash
DEBUG_MODE=true python3 voice_bot.py > voice.log 2>&1

# View in real-time
tail -f voice.log

# Search for errors
grep ERROR voice.log
```

### Enable Audio File Saving
Edit voice_config.py:
```python
SAVE_AUDIO_FILES = True
AUDIO_FILES_DIR = "./voice_audio_debug"
```

Then recorded and TTS audio will be saved for analysis.

---

## File Structure on Jetson

```
/home/ubuntu/robot\ dog/home-companion/
├── voice_config.py              # Configuration (edit this)
├── voice_module.py              # Audio processing (don't edit)
├── voice_commands.py            # Command routing (don't edit)
├── voice_bot.py                 # Main bot (don't edit)
├── requirements_voice.txt       # Dependencies
├── setup_voice.sh               # Installation script
├── .env                         # Your API key (create this)
├── voice.log                    # Log file (created by bot)
└── voice_audio_debug/           # Audio files (if SAVE_AUDIO_FILES=True)
    ├── recorded_20240410_101234.wav
    └── tts_20240410_101234.mp3
```

---

## Next Steps

After basic voice bot is working:

1. **Implement sport command execution**: Edit voice_bot.py to actually execute tricks
2. **Add custom voice commands**: Extend voice_commands.py with domain-specific commands
3. **Add Slack integration**: Send commands via Slack, receive responses
4. **Add home automation**: Execute smart home actions based on voice commands
5. **Local wake word detection**: Faster, lower latency, privacy-friendly

---

## Getting Help

If something isn't working:

1. **Check logs**: `DEBUG_MODE=true python3 voice_bot.py`
2. **Test each component separately**: Follow Step 4 above
3. **Check network**: `ping 192.168.123.161`
4. **Verify API key**: Make sure it's in .env and valid
5. **Check Go2 app**: Make sure robot is online and responsive
6. **Review error messages**: They often tell you exactly what's wrong

---

## Summary

You now have a complete voice command interface that:
- ✓ Records from Go2's built-in microphone via WebRTC
- ✓ Transcribes speech using OpenAI Whisper
- ✓ Routes commands to built-in or GPT-4 handlers
- ✓ Generates responses using OpenAI TTS
- ✓ Plays audio through Go2's built-in speaker
- ✓ Runs continuously on the Jetson
- ✓ Handles errors gracefully
- ✓ Logs everything for debugging

Good luck! 🚀
