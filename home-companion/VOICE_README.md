# Fido Voice Bot - Home Companion Voice Interface

A complete voice interface system for the Unitree Go2 EDU Plus robot dog running on a Jetson Orin NX. This allows you to control Fido with natural spoken commands.

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements_voice.txt
   sudo apt-get install ffmpeg portaudio19-dev
   ```

2. **Set up your .env file** (in the parent directory):
   ```
   OPENAI_API_KEY=sk-your-key-here
   DOG_NAME=Fido
   DEBUG_MODE=false
   ```

3. **Start the voice bot:**
   ```bash
   python voice_bot.py
   ```

4. **Speak to Fido:**
   - Wait for the "Listening" prompt
   - Say: "Hey Fido, what's the weather?" or "Fido, tell me a joke"
   - Listen for the response via speaker

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       VOICE BOT PIPELINE                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. LISTEN FOR WAKE WORD                                        │
│     └─> voice_module.py::detect_speech()                       │
│         Waits for user to speak using energy-based VAD          │
│                                                                 │
│  2. RECORD COMMAND AUDIO                                        │
│     └─> voice_module.py::record_command()                      │
│         Records microphone input until silence detected         │
│                                                                 │
│  3. TRANSCRIBE WITH WHISPER API                                │
│     └─> voice_module.py::transcribe_audio()                    │
│         Sends audio to OpenAI Whisper for speech-to-text       │
│                                                                 │
│  4. ROUTE COMMAND & GENERATE RESPONSE                          │
│     └─> voice_commands.py::route_command()                     │
│         Checks built-in handlers or uses GPT-4 for response    │
│                                                                 │
│  5. GENERATE SPEECH WITH TTS API                               │
│     └─> voice_module.py::text_to_speech()                      │
│         Sends response text to OpenAI TTS API                  │
│                                                                 │
│  6. PLAY AUDIO RESPONSE                                         │
│     └─> voice_module.py::play_audio()                          │
│         Plays MP3 response through speaker                     │
│                                                                 │
│  REPEAT (go back to step 1)                                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## File Overview

### Core Modules

#### `voice_config.py` - Configuration & Settings
All voice parameters in one place. Edit this to customize:
- Audio device indices (microphone, speaker)
- Wake word thresholds
- OpenAI API settings
- Dog personality
- Debug options

**Key settings:**
```python
MICROPHONE_DEVICE_INDEX = None     # Use system default
SPEAKER_DEVICE_INDEX = None        # Use system default
VOICE_THRESHOLD_DB = -40           # Wake sensitivity
WAKE_WORDS = ["fido", "hey fido"]  # Wake words
OPENAI_VOICE = "nova"              # TTS voice (alloy, echo, fable, nova, onyx, shimmer)
```

#### `voice_module.py` - Audio I/O & API Integration
Handles all audio capture, transcription, and playback:

**Functions:**
- `detect_speech()` - Wait for user to speak (VAD)
- `record_command()` - Record microphone until silence
- `transcribe_audio()` - Send audio to Whisper API
- `text_to_speech()` - Generate speech via TTS API
- `play_audio()` - Play audio through speaker
- `list_audio_devices()` - Show available microphones/speakers

**Testing:**
```bash
python voice_module.py list-devices      # Find audio devices
python voice_module.py test-record       # Test microphone
python voice_module.py test-transcribe   # Test Whisper API
python voice_module.py test-tts          # Test text-to-speech
```

#### `voice_commands.py` - Command Routing & Responses
Routes commands to handlers and generates personality responses:

**Built-in Commands:**
- Greetings: "Hello", "Hi"
- Help: "What can you do?", "Help"
- Jokes: "Tell me a joke"
- Tricks: "Do a trick", "Dance"
- Weather: "What's the weather?"
- Time: "What time is it?"
- Name: "What's your name?"

**Personality Responses:**
For unrecognized commands, uses GPT-4 to generate contextual responses as Fido.

**Testing:**
```bash
python voice_commands.py  # Run test commands
```

#### `voice_bot.py` - Main Entry Point
The orchestrator that ties everything together. Runs the continuous listen → record → transcribe → respond loop.

**Usage:**
```bash
python voice_bot.py                 # Start the bot
DEBUG_MODE=true python voice_bot.py # Enable debug logging
```

## Configuration Guide

### 1. Find Your Audio Devices

```bash
python voice_module.py list-devices
```

Output:
```
[0] Built-in Audio Analog Stereo
    Channels (In/Out): 2/2
    Sample Rate: 48000 Hz

[1] USB Audio Device
    Channels (In/Out): 1/2
    Sample Rate: 44100 Hz
```

Update `voice_config.py`:
```python
MICROPHONE_DEVICE_INDEX = 1    # Use USB device
SPEAKER_DEVICE_INDEX = 0       # Use Built-in speakers
```

### 2. Adjust Wake Word Detection

If Fido isn't waking up:

**Too sensitive (false positives)?**
```python
VOICE_THRESHOLD_DB = -30  # Increase (less sensitive)
ENERGY_THRESHOLD = 1000   # Increase (higher threshold)
```

**Not sensitive enough?**
```python
VOICE_THRESHOLD_DB = -50  # Decrease (more sensitive)
ENERGY_THRESHOLD = 300    # Decrease (lower threshold)
```

**Test with debug mode:**
```bash
DEBUG_MODE=true python voice_module.py test-record
# Watch the audio levels and adjust
```

### 3. Customize Fido's Personality

Edit `voice_config.py`:
```python
DOG_NAME = "Fido"
DOG_PERSONALITY = "enthusiastic and friendly dog who loves people and helps with tasks"
```

The personality is sent to GPT-4 when generating responses. Make it fun!

### 4. Choose a TTS Voice

Options: `alloy`, `echo`, `fable`, `nova`, `onyx`, `shimmer`

```python
OPENAI_VOICE = "nova"  # Friendly and warm
```

Test different voices:
```bash
python voice_module.py test-tts  # Uses current OPENAI_VOICE
```

## Troubleshooting

### "No microphone detected"

1. Check hardware connection:
   ```bash
   arecord -l        # List recording devices
   alsamixer         # Check audio levels
   ```

2. List available devices:
   ```bash
   python voice_module.py list-devices
   ```

3. Update `voice_config.py` with correct device index

### "Failed to transcribe" or "OpenAI API error"

1. Verify API key:
   ```bash
   echo $OPENAI_API_KEY
   ```

2. Check you have API credits: https://platform.openai.com/account/usage/overview

3. Test API directly:
   ```python
   from openai import OpenAI
   client = OpenAI(api_key="sk-...")
   models = client.models.list()
   print(models)
   ```

### "Cannot play audio" or "No speaker output"

1. Check speaker connection:
   ```bash
   speaker-test -t sine -f 440 -l 1  # Play test tone
   ```

2. Test audio playback:
   ```bash
   python voice_module.py test-tts
   ```

3. Check device index in `voice_config.py`

### "ModuleNotFoundError: pyaudio"

PyAudio requires system audio libraries:

```bash
# Install audio development headers
sudo apt-get install portaudio19-dev libportaudio2 python3.8-dev

# Install PyAudio
pip install --user --no-cache-dir pyaudio

# Or use system package
sudo apt-get install python3-pyaudio
```

### Jetson-Specific Issues

The Jetson Orin NX runs Python 3.8, which has some compatibility considerations:

1. **NumPy compatibility:**
   ```bash
   pip install numpy==1.21.0  # Compatible with Python 3.8
   ```

2. **Building packages:**
   ```bash
   pip install --user --no-cache-dir --no-binary numpy,scipy pyaudio
   ```

3. **FFmpeg (required for MP3 playback):**
   ```bash
   sudo apt-get install ffmpeg
   ffmpeg -version  # Verify installation
   ```

## Command Examples

Once the bot is running, try these:

```
User: "Hey Fido, what's the weather?"
Fido: I don't have access to real-time weather, but it's a beautiful day to play fetch!

User: "Fido, tell me a joke"
Fido: Why do dogs run in circles? Because it's hard to run in squares!

User: "Fido, do a trick"
Fido: I can do a spin! Wheee! Did you see that?

User: "Fido, what time is it?"
Fido: It's 3:45 PM. Time for treats, maybe?

User: "Fido, help"
Fido: I can help with lots of things! Try asking me about jokes, tricks, or just chat with me.

User: "Fido, what's your favorite toy?"  (Custom question)
Fido: [GPT-4 generates response] My favorite toy is anything we can play with together!
```

## Performance Notes

### OpenAI API Costs

The voice system makes three API calls per interaction:

1. **Whisper (STT)** - ~$0.02 per minute of audio
2. **GPT-4 (Personality)** - ~$0.03 per 1K tokens
3. **TTS** - ~$0.015 per 1K characters

Budget estimate:
- 100 interactions/day = ~$2-3/day
- Mostly chat = ~$20-30/month

### Latency

Typical response time: 2-4 seconds per interaction
- Recording: 1-2s
- Whisper API: 0.5-1s
- GPT-4: 0.5-1s
- TTS: 0.5-1s
- Playback: 1-3s

### Power Consumption

PyAudio streaming on Jetson Orin NX:
- Idle microphone listening: ~2W
- Recording: ~3W
- Playing audio: ~2W

## Development Guide

### Adding New Commands

Edit `voice_commands.py` and add a handler:

```python
def _handle_custom_command(text: str) -> Optional[str]:
    """Handle custom command requests."""
    keywords = ["keyword1", "keyword2"]
    if any(kw in text.lower() for kw in keywords):
        return "Your response here"
    return None

# Add to handlers list in route_command()
handlers = [
    _handle_greeting,
    _handle_custom_command,  # Add here
    _handle_help,
    ...
]
```

### Changing Wake Words

Edit `voice_config.py`:

```python
WAKE_WORDS = ["hey robot", "robot", "fido"]  # Custom wake words
```

The system does substring matching, so "hey fido" will match "hey fido, tell me a joke"

### Disabling Features

Turn off wake word detection to always listen:

```python
# voice_config.py
ENABLE_WAKE_WORD_DETECTION = False
```

Turn off personality responses (use only built-in commands):

```python
# voice_config.py
ENABLE_PERSONALITY_RESPONSE = False
```

## Integration with Robot Dog

The voice module is designed to work alongside Unitree Go2 SDK. You can add commands that trigger robot actions:

```python
# In voice_commands.py
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.go2.sport.sport_client import SportClient

def _handle_robot_action(text: str) -> Optional[str]:
    if "sit" in text.lower():
        # Trigger robot sit command
        client.RobotControl(api_id=5, param=0)
        return "Woof! I'm sitting now!"
    return None
```

## Support & Documentation

- **Repository:** gfriedlander78/fido
- **Docs:** This directory
- **OpenAI API Docs:** https://platform.openai.com/docs/api-reference
- **Unitree Go2 SDK:** https://github.com/unitreerobotics/unitree_sdk2_python

## License

Part of the Fido Home Companion project. See main repository for license.

---

**Created for Greg Friedlander's Unitree Go2 EDU Plus robot dog**
