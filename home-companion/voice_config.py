"""
Voice Configuration Module for Fido Home Companion - Go2 WebRTC Edition

This module centralizes all audio and voice settings for the voice interface.
The Fido voice system uses the Go2 EDU Plus robot's built-in microphone and speaker
via WebRTC connection.

Key Settings:
- Go2 IP address and WebRTC connection method
- Wake word detection thresholds
- Recording and playback parameters
- OpenAI API keys and voice settings
- Audio parameters (48kHz stereo for Go2 mic, converted to 16kHz mono for Whisper)

Environment Variables:
- OPENAI_API_KEY: Your OpenAI API key for Whisper and TTS
- DOG_NAME: Name of the robot (default: "Fido")
- DEBUG_MODE: Enable debug logging (default: "false")
- GO2_IP: IP address of the Go2 main board (default: "192.168.123.161")
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


# ── Go2 Robot Configuration ────────────────────────────────────────────────────
# The Go2 robot's built-in mic and speaker are on the main control board,
# NOT the Jetson. We connect via WebRTC to the Go2's IP address.

GO2_IP = os.getenv("GO2_IP", "192.168.123.161")  # Go2 main board IP address
GO2_CONNECTION_METHOD = "LocalSTA"  # Connection method for the Jetson (local network)


# ── Go2 Audio Hardware Settings ────────────────────────────────────────────────
# The Go2's built-in microphone and speaker are accessed via WebRTC
# Mic: 48kHz stereo 16-bit PCM (from Go2 main board)
# Speaker: Audio playback via WebRTCAudioHub (upload WAV, play by UUID)

GO2_MIC_SAMPLE_RATE = 48000  # Go2 mic captures at 48kHz (DO NOT CHANGE)
GO2_MIC_CHANNELS = 2         # Go2 mic is stereo (DO NOT CHANGE)

# Whisper API requires 16kHz mono audio, so we downsample and convert
WHISPER_SAMPLE_RATE = 16000  # Whisper API requirement
WHISPER_CHANNELS = 1         # Mono for Whisper API
WHISPER_FORMAT = "int16"     # 16-bit signed integer PCM


# ── Audio Recording Settings ──────────────────────────────────────────────────
# How long to record and when to stop

MAX_RECORD_SECONDS = 10      # Maximum time to record a single command
SILENCE_THRESHOLD_SECONDS = 1.5  # Duration of silence to end recording
SILENCE_CHECK_INTERVAL = 0.1  # How often to check for silence (in seconds)

# Energy threshold: minimum floor for speech detection
# The actual threshold is dynamically calibrated from background noise,
# but will never go below this value. Raise if bot triggers on ambient noise.
ENERGY_THRESHOLD = 500       # Minimum energy to consider as speech (lowered for Go2 mic)
                             # Higher = less sensitive to quiet speech

# Number of audio frames to use for background noise calibration
# At ~50 frames/sec from WebRTC, 50 frames = ~1 second of calibration
ENERGY_CALIBRATION_FRAMES = 50


# ── Wake Word Detection ────────────────────────────────────────────────────────
# The system listens for "fido" or "hey fido" to activate

WAKE_WORDS = [
    "hey",          # Primary wake word - simple, always recognized by Whisper
    "hey fido",     # Full form still works
    "fido",         # Legacy, in case Whisper prompt hint fixes it
]
WAKE_WORD_CONFIDENCE = 0.5         # Confidence threshold for wake word matching (0.0-1.0)


# ── OpenAI API Settings ────────────────────────────────────────────────────────
# API keys and model settings for Whisper (speech-to-text) and TTS (text-to-speech)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")  # Your OpenAI API key
OPENAI_MODEL_STT = "whisper-1"      # Speech-to-text model
OPENAI_MODEL_TTS = "tts-1"          # Text-to-speech model (fast, 24kHz)
OPENAI_VOICE = "nova"               # Voice for TTS: alloy, echo, fable, nova, onyx, shimmer
OPENAI_TTS_SPEED = 1.0              # Speech speed: 0.25 to 4.0 (1.0 is normal)
OPENAI_API_TIMEOUT = 30             # Seconds to wait for API response


# ── Personality Settings ───────────────────────────────────────────────────────
# Fido's name and personality for responses

DOG_NAME = os.getenv("DOG_NAME", "Fido")
DOG_PERSONALITY = "enthusiastic and friendly dog who loves people and loves helping"
DOG_MAX_RESPONSE_LENGTH = 200  # Characters - keep responses concise for TTS


# ── Logging & Debugging ────────────────────────────────────────────────────────
# Enable debug output and audio file saving for troubleshooting

DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"
LOG_AUDIO_LEVELS = True            # Print audio energy levels during recording
SAVE_AUDIO_FILES = True            # Save raw audio to disk (for debugging)
AUDIO_FILES_DIR = "./voice_audio_debug"  # Where to save audio files


# ── Feature Flags ──────────────────────────────────────────────────────────────
# Enable or disable features

ENABLE_WAKE_WORD_DETECTION = True  # Listen for wake word before processing
ENABLE_COMMAND_ROUTING = True      # Route commands to specific handlers
ENABLE_PERSONALITY_RESPONSE = True # Generate personality responses via GPT-4


def validate_config():
    """
    Validate that all required settings are present.
    Raises an error if critical settings are missing.
    """
    if not OPENAI_API_KEY:
        raise ValueError(
            "OPENAI_API_KEY not set in .env file. "
            "Please create a .env file and add: OPENAI_API_KEY=your-key-here"
        )

    if not GO2_IP:
        raise ValueError("GO2_IP not set. Please check your .env file.")

    # Warn if settings might cause issues
    if GO2_MIC_SAMPLE_RATE != 48000:
        print("WARNING: GO2_MIC_SAMPLE_RATE should be 48000 (Go2 mic native rate)")

    if GO2_MIC_CHANNELS != 2:
        print("WARNING: GO2_MIC_CHANNELS should be 2 (Go2 mic is stereo)")

    if WHISPER_SAMPLE_RATE != 16000:
        print("WARNING: WHISPER_SAMPLE_RATE should be 16000 for Whisper API")

    if WHISPER_CHANNELS != 1:
        print("WARNING: WHISPER_CHANNELS should be 1 (mono) for Whisper API")

    print("✓ Voice configuration validated successfully")


if __name__ == "__main__":
    # Quick test: print all settings
    print("=== Fido Voice Configuration ===")
    print(f"Dog Name: {DOG_NAME}")
    print(f"Go2 IP: {GO2_IP}")
    print(f"Wake Words: {WAKE_WORDS}")
    print(f"Go2 Mic: {GO2_MIC_SAMPLE_RATE}Hz, {GO2_MIC_CHANNELS} channels")
    print(f"Whisper: {WHISPER_SAMPLE_RATE}Hz, {WHISPER_CHANNELS} channel")
    print(f"API Key Set: {'Yes' if OPENAI_API_KEY else 'No'}")
    print(f"Debug Mode: {DEBUG_MODE}")
    validate_config()
