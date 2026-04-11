# Fido Voice Bot - Complete File Index

A comprehensive voice command interface for Unitree Go2 EDU Plus running on Jetson Orin NX (Python 3.8).

## Start Here

1. **First Time Setup?** → Read [VOICE_QUICK_START.md](VOICE_QUICK_START.md) (5 min)
2. **Full Documentation?** → Read [VOICE_README.md](VOICE_README.md) (comprehensive)
3. **Want to Start?** → Run `./setup_voice.sh` (automated setup)
4. **Ready to Run?** → Execute `python voice_bot.py`

## Files Overview

### Core Executable

#### `voice_bot.py` - Main Entry Point
**What:** The main orchestrator that ties everything together.
**Run:** `python voice_bot.py`
**Size:** 9.3 KB
**Contains:**
- FidoVoiceBot class - Main control loop
- Session management and error handling
- Signal handlers for graceful shutdown
- Statistics reporting

**Key Functions:**
- `run()` - Main listening loop
- `_generate_and_play_response()` - Handles TTS and playback

**Testing:**
```bash
python voice_bot.py                 # Start listening
DEBUG_MODE=true python voice_bot.py # With verbose logging
```

---

### Configuration & Customization

#### `voice_config.py` - Central Configuration
**What:** All settings in one place. Highly commented for non-developers.
**Size:** 5.6 KB
**Edit this to customize:**
- Audio device indices (microphone, speaker)
- Wake word and sensitivity thresholds
- OpenAI API settings
- Dog personality and name
- Debug options
- Feature flags

**Key Settings:**
```python
MICROPHONE_DEVICE_INDEX = None        # Auto-detect
SPEAKER_DEVICE_INDEX = None           # Auto-detect
VOICE_THRESHOLD_DB = -40              # Wake sensitivity
WAKE_WORDS = ["fido", "hey fido"]     # Wake words
OPENAI_VOICE = "nova"                 # TTS voice
DOG_NAME = "Fido"                     # Dog's name
DOG_PERSONALITY = "enthusiastic..."   # Personality
```

**Functions:**
- `validate_config()` - Check all settings at startup

---

### Audio & API Integration

#### `voice_module.py` - Audio I/O & API Calls
**What:** Handles microphone input, speaker output, and OpenAI API integration.
**Size:** 16 KB
**Contains:**
- Audio device management (PyAudio)
- Voice Activity Detection (VAD) using energy thresholds
- Whisper API integration (speech-to-text)
- TTS API integration (text-to-speech)
- MP3 audio playback
- RMS energy calculations for audio levels

**Key Functions:**
```python
detect_speech()        # Wait for user to speak
record_command()       # Record until silence detected
transcribe_audio()     # Whisper API call
text_to_speech()       # TTS API call
play_audio()           # Speaker playback
list_audio_devices()   # Show available devices
```

**Testing & Debugging:**
```bash
python voice_module.py list-devices      # List audio devices
python voice_module.py test-record       # Test microphone
python voice_module.py test-transcribe   # Test Whisper API
python voice_module.py test-tts          # Test TTS + speaker
```

**For Development:**
- `_calculate_rms()` - Calculate audio loudness
- `_calculate_db()` - Convert RMS to decibels
- `_get_audio_interface()` - Initialize PyAudio

---

### Command Processing

#### `voice_commands.py` - Command Routing & Responses
**What:** Routes spoken commands to handlers and generates responses.
**Size:** 13 KB
**Contains:**
- Wake word detection
- 7 built-in command handlers
- GPT-4 personality response generator
- Command routing logic

**Built-in Handlers:**
```python
_handle_greeting()    # Greetings (hello, hi)
_handle_help()        # Help/capabilities
_handle_joke()        # Jokes
_handle_trick()       # Tricks
_handle_weather()     # Weather queries
_handle_time()        # Time requests
_handle_name()        # Name questions
```

**Key Functions:**
```python
route_command()              # Main entry point
contains_wake_word()         # Check for wake word
generate_personality_response() # GPT-4 fallback
quick_response()             # Testing helper
```

**Testing:**
```bash
python voice_commands.py     # Run test commands
```

---

### Optional Robot Integration

#### `voice_robot_integration.py` - Unitree SDK Integration
**What:** Example integration with Unitree Go2 robot dog for voice-triggered actions.
**Size:** 12 KB
**Contains:**
- Robot SDK initialization (Sport Client)
- Robot action handlers (sit, stand, walk, backflip, etc.)
- Combined voice + robot command router

**Robot Action Functions:**
```python
robot_sit()       # Make robot sit
robot_stand()     # Make robot stand
robot_lie_down()  # Make robot lie down
robot_walk()      # Make robot walk
robot_trot()      # Make robot trot
robot_backflip()  # Make robot backflip
robot_dance()     # Make robot dance
robot_stop()      # Stop motion
```

**Main Function:**
```python
voice_command_with_robot_actions()  # Combined voice + action
```

**How to Use:**
1. Set `ROBOT_CONNECTED=true` in .env
2. Import in voice_bot.py instead of route_command
3. Say "Fido, sit!" to trigger actions

---

## Installation & Setup

### Automated Setup

```bash
chmod +x setup_voice.sh
./setup_voice.sh
```

This automatically:
1. Updates system packages
2. Installs audio libraries (PortAudio, FFmpeg, ALSA)
3. Installs Python development headers
4. Creates virtual environment (optional)
5. Installs Python packages
6. Verifies installation
7. Shows troubleshooting guide

### Manual Setup

1. **Install system dependencies:**
   ```bash
   sudo apt-get update
   sudo apt-get install -y portaudio19-dev python3.8-dev ffmpeg alsa-utils
   ```

2. **Install Python packages:**
   ```bash
   pip install -r requirements_voice.txt
   ```

3. **Configure OpenAI API:**
   ```bash
   echo "OPENAI_API_KEY=sk-your-key" >> ../.env
   ```

4. **Find audio devices:**
   ```bash
   python voice_module.py list-devices
   ```

5. **Update audio device indices in voice_config.py if needed**

6. **Start the bot:**
   ```bash
   python voice_bot.py
   ```

---

## Documentation Files

### `VOICE_QUICK_START.md`
**For:** Getting started in 5 minutes
**Contains:**
- Pre-flight checklist
- Step-by-step installation
- Quick commands to try
- Basic troubleshooting
- Background/service setup

### `VOICE_README.md`
**For:** Complete documentation and reference
**Contains:**
- System architecture diagram
- Detailed file descriptions
- Configuration guide with examples
- Comprehensive troubleshooting
- Development guide for adding features
- Performance and cost analysis
- Integration examples

### `VOICE_INDEX.md`
**For:** This file - navigation and quick reference

---

## Requirements & Dependencies

### `requirements_voice.txt`
**Size:** 2.9 KB
**Core Packages:**
- `openai>=1.3.0` - OpenAI API client
- `pyaudio>=0.2.13` - Microphone/speaker I/O
- `numpy==1.21.0` - Signal processing (Python 3.8 compatible)
- `python-dotenv>=0.19.0` - Environment variable loading

**System Packages:**
- `portaudio19-dev` - PyAudio development headers
- `libportaudio2` - PortAudio library
- `python3.8-dev` - Python development headers
- `ffmpeg` - MP3 decoding
- `alsa-utils` - Audio testing tools (optional)

---

## Setup Script

### `setup_voice.sh`
**Size:** 5.4 KB
**What:** Automated installation for Jetson Orin NX
**Run:**
```bash
chmod +x setup_voice.sh
./setup_voice.sh
```

**Does:**
1. Updates system packages
2. Installs audio development libraries
3. Installs Python development headers
4. Creates virtual environment (optional)
5. Installs Python packages
6. Verifies installation
7. Provides troubleshooting guide

**Features:**
- Color-coded output for clarity
- Error handling with exit on failure
- Verification checks at end
- Helpful troubleshooting section

---

## Quick Reference

### Start Voice Bot
```bash
python voice_bot.py
```

### Test Components
```bash
python voice_module.py list-devices      # List audio devices
python voice_module.py test-record       # Test microphone
python voice_module.py test-transcribe   # Test Whisper
python voice_module.py test-tts          # Test TTS
python voice_commands.py                 # Test routing
```

### Configure Settings
Edit `voice_config.py`:
```python
MICROPHONE_DEVICE_INDEX = 1        # Which mic to use
VOICE_THRESHOLD_DB = -40           # Wake sensitivity
WAKE_WORDS = ["fido", "hey fido"]  # Custom wake words
OPENAI_VOICE = "nova"              # TTS voice
DOG_NAME = "Fido"                  # Dog's name
```

### Enable Debug Logging
```bash
DEBUG_MODE=true python voice_bot.py
```

### Run in Background
```bash
nohup python voice_bot.py > voice.log 2>&1 &
tail -f voice.log
```

---

## Common Tasks

### Find Your Audio Devices
```bash
python voice_module.py list-devices
```

### Test Microphone
```bash
python voice_module.py test-record
```

### Test Text-to-Speech
```bash
python voice_module.py test-tts
```

### Add Custom Command
Edit `voice_commands.py` and add a handler:
```python
def _handle_custom(text: str) -> Optional[str]:
    if "keyword" in text.lower():
        return "Your response"
    return None
```

### Change Wake Words
Edit `voice_config.py`:
```python
WAKE_WORDS = ["hey robot", "robot", "fido"]
```

### Connect Robot Actions
Import in `voice_bot.py`:
```python
from voice_robot_integration import voice_command_with_robot_actions
response = voice_command_with_robot_actions(transcription)
```

---

## Troubleshooting

### No Microphone Detected
1. Check connection: `arecord -l`
2. List devices: `python voice_module.py list-devices`
3. Update indices in `voice_config.py`

### API Key Error
1. Verify .env has `OPENAI_API_KEY=sk-...`
2. Test: `echo $OPENAI_API_KEY`
3. Check for API credits: https://platform.openai.com

### PyAudio Won't Install
```bash
sudo apt-get install portaudio19-dev python3.8-dev
pip install --user --no-cache-dir pyaudio
```

### Can't Hear Response
1. Check speaker: `speaker-test -t sine -f 440 -l 1`
2. Check device: `python voice_module.py list-devices`
3. Update `SPEAKER_DEVICE_INDEX` in voice_config.py
4. Verify ffmpeg: `ffmpeg -version`

---

## Architecture

```
┌─ User speaks "Hey Fido, tell me a joke" ─┐
│                                           │
└─→ voice_module::detect_speech()          │
    (Listen for audio above threshold)      │
│                                           │
└─→ voice_module::record_command()         │
    (Record microphone until silence)       │
│                                           │
└─→ voice_module::transcribe_audio()       │
    (Send to OpenAI Whisper API)           │
│                                           │
└─→ voice_commands::route_command()        │
    (Match to handler or GPT-4)            │
│                                           │
└─→ voice_module::text_to_speech()         │
    (Generate speech via OpenAI TTS)       │
│                                           │
└─→ voice_module::play_audio()             │
    (Play through speaker)                  │
│                                           │
└─→ LOOP BACK                              │
```

---

## Performance

**Latency per interaction:**
- Wake word detection: < 100ms
- Recording: 1-2 seconds
- Whisper API: 0.5-1 second
- GPT-4: 0.5-1 second
- TTS API: 0.5-1 second
- Playback: 1-3 seconds
- **Total: 3-8 seconds**

**API Costs (April 2026):**
- Whisper: $0.02/minute
- GPT-4: $0.03/1K tokens
- TTS: $0.015/1K characters

**Monthly Budget:**
- 10 commands/day: ~$6
- 50 commands/day: ~$30
- 100 commands/day: ~$60

---

## Support & Resources

- **OpenAI API:** https://platform.openai.com/docs
- **Unitree Go2 SDK:** https://github.com/unitreerobotics/unitree_sdk2_python
- **PyAudio Docs:** https://people.csail.mit.edu/hubert/pyaudio/
- **NumPy Docs:** https://numpy.org/doc/

---

## File Summary

| File | Size | Purpose |
|------|------|---------|
| `voice_bot.py` | 9.3K | Main orchestrator & entry point |
| `voice_config.py` | 5.6K | Central configuration |
| `voice_module.py` | 16K | Audio I/O & API integration |
| `voice_commands.py` | 13K | Command routing & responses |
| `voice_robot_integration.py` | 12K | Unitree SDK integration |
| `requirements_voice.txt` | 2.9K | Python dependencies |
| `setup_voice.sh` | 5.4K | Automated setup script |
| `VOICE_README.md` | 12K | Full documentation |
| `VOICE_QUICK_START.md` | 6.2K | Quick start guide |
| `VOICE_INDEX.md` | This file | Navigation & reference |

**Total: 81.8 KB of code + documentation**

---

## Getting Started

1. Run setup: `./setup_voice.sh`
2. Add API key to .env: `OPENAI_API_KEY=sk-...`
3. Test audio: `python voice_module.py list-devices`
4. Start bot: `python voice_bot.py`
5. Say: "Hey Fido, hello!"

That's it! Enjoy your voice-controlled robot dog!

---

*Created for Greg Friedlander's Unitree Go2 EDU Plus*
*All American Entertainment - Durham, NC*
*Jetson Orin NX 16GB (Python 3.8.10)*
