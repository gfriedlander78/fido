"""
Voice Interface Module for Fido Home Companion - Go2 WebRTC Edition

This module handles all voice input/output operations using the Go2 EDU Plus
robot's built-in microphone and speaker:

1. Connects to Go2 via WebRTC (main board at 192.168.123.161)
2. Records audio from the Go2's built-in mic (48kHz stereo PCM)
3. Detects when user is speaking (energy-based voice activity detection)
4. Sends audio to OpenAI Whisper API for transcription
5. Sends response text to OpenAI TTS API for speech synthesis
6. Plays audio response through the Go2's speaker (via AudioHub upload+play)

Key Functions:
    - connect_to_go2(): Establish WebRTC connection to Go2
    - record_command(): Record audio until silence detected
    - transcribe_audio(): Send to Whisper API
    - text_to_speech(): Generate speech from text
    - play_audio_on_go2(): Upload and play audio on Go2

All operations are async using asyncio.
"""

import asyncio
import io
import json
import logging
import numpy as np
import os
import time
import wave
from typing import Optional, Callable, Tuple

from openai import OpenAI
from unitree_webrtc_connect import UnitreeWebRTCConnection, WebRTCConnectionMethod
from unitree_webrtc_connect.webrtc_audiohub import WebRTCAudioHub

# Import configuration
from voice_config import (
    GO2_IP,
    GO2_CONNECTION_METHOD,
    GO2_MIC_SAMPLE_RATE,
    GO2_MIC_CHANNELS,
    WHISPER_SAMPLE_RATE,
    WHISPER_CHANNELS,
    MAX_RECORD_SECONDS,
    SILENCE_THRESHOLD_SECONDS,
    SILENCE_CHECK_INTERVAL,
    ENERGY_THRESHOLD,
    ENERGY_CALIBRATION_FRAMES,
    OPENAI_API_KEY,
    OPENAI_MODEL_STT,
    OPENAI_MODEL_TTS,
    OPENAI_VOICE,
    OPENAI_TTS_SPEED,
    OPENAI_API_TIMEOUT,
    DOG_NAME,
    DEBUG_MODE,
    LOG_AUDIO_LEVELS,
    SAVE_AUDIO_FILES,
    AUDIO_FILES_DIR,
)


# Set up logging
logging.basicConfig(
    level=logging.DEBUG if DEBUG_MODE else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize OpenAI client for Whisper and TTS
openai_client = OpenAI(api_key=OPENAI_API_KEY, timeout=OPENAI_API_TIMEOUT)

# Global state for recording
class AudioRecorderState:
    """Manages state during audio recording"""
    def __init__(self):
        self.audio_frames = []  # List of audio frame arrays
        self.recording = False
        self.silence_duration = 0.0
        self.lock = asyncio.Lock()
        self.stream_ended = asyncio.Event()
        self.active = True  # Set to False when this cycle is done


# ────────────────────────────────────────────────────────────────────────────────
# Go2 Connection Management
# ────────────────────────────────────────────────────────────────────────────────

async def connect_to_go2() -> UnitreeWebRTCConnection:
    """
    Establish WebRTC connection to the Go2 robot's main board.

    The Go2's microphone and speaker are on the main board at 192.168.123.161,
    NOT on the Jetson. We connect via LocalSTA (local network connection).

    Returns:
        UnitreeWebRTCConnection: Connected WebRTC connection object

    Raises:
        Exception: If connection fails
    """
    try:
        logger.info(f"Connecting to Go2 at {GO2_IP} via {GO2_CONNECTION_METHOD}...")

        # Create connection using LocalSTA method
        conn = UnitreeWebRTCConnection(
            connectionMethod=WebRTCConnectionMethod.LocalSTA,
            ip=GO2_IP
        )

        # Establish the WebRTC connection
        await conn.connect()
        logger.info("✓ WebRTC connection established successfully")

        return conn

    except Exception as e:
        logger.error(f"Failed to connect to Go2: {e}")
        raise


# ────────────────────────────────────────────────────────────────────────────────
# Audio Recording from Go2 Microphone
# ────────────────────────────────────────────────────────────────────────────────

def _calculate_frame_energy(frame_data: np.ndarray) -> float:
    """
    Calculate the energy level of an audio frame.

    Energy is calculated as the RMS (Root Mean Square) of the audio samples.
    Higher energy = louder audio.

    Args:
        frame_data: Audio frame as numpy array (int16)

    Returns:
        Energy value (float)
    """
    if len(frame_data) == 0:
        return 0.0

    # Convert to float and calculate RMS
    frame_float = frame_data.astype(np.float32)
    rms = np.sqrt(np.mean(frame_float ** 2))
    return float(rms)


async def record_command(
    conn: UnitreeWebRTCConnection,
    timeout_seconds: int = 30,
    on_recording_started: Optional[Callable[[], None]] = None,
) -> Optional[bytes]:
    """
    Record audio from the Go2's built-in microphone until silence is detected.

    Process:
    1. Enable the Go2's microphone via WebRTC
    2. Calibrate background noise level over first few frames
    3. Wait for user to start speaking (energy well above background)
    4. Record until silence is detected (energy drops back to background)
    5. Downsample from 48kHz stereo to 16kHz mono for Whisper API

    Args:
        conn: Connected UnitreeWebRTCConnection object
        timeout_seconds: Max time to wait for user input (default: 30)
        on_recording_started: Optional callback when recording begins

    Returns:
        Audio bytes (16kHz mono WAV) or None if timeout/error
    """
    logger.info("Preparing to record from Go2 microphone...")

    try:
        # Enable the Go2's microphone
        conn.audio.switchAudioChannel(True)
        logger.info("Go2 microphone enabled (48kHz stereo)")

        state = AudioRecorderState()
        state.calibrating = True
        state.calibration_energies = []
        state.dynamic_threshold = ENERGY_THRESHOLD  # fallback
        state.frames_received = 0
        state.speech_frame_count = 0  # consecutive speech frames needed
        start_time = time.time()

        async def audio_frame_handler(frame):
            """Handle incoming audio frames from Go2 mic"""
            nonlocal start_time

            # Stop processing once we've detected end of speech or this cycle is done
            if state.stream_ended.is_set() or not state.active:
                return

            try:
                # Convert frame to numpy array (16-bit PCM)
                audio_data = np.frombuffer(frame.to_ndarray(), dtype=np.int16)
                energy = _calculate_frame_energy(audio_data)
                state.frames_received += 1

                async with state.lock:
                    # Phase 1: Calibration (measure background noise)
                    if state.calibrating:
                        state.calibration_energies.append(energy)
                        if LOG_AUDIO_LEVELS:
                            logger.debug(f"Calibration frame {state.frames_received}: energy={energy:.0f}")

                        if len(state.calibration_energies) >= ENERGY_CALIBRATION_FRAMES:
                            # Calculate dynamic threshold from background noise
                            avg_noise = np.mean(state.calibration_energies)
                            max_noise = np.max(state.calibration_energies)
                            # Threshold = 3x average background, minimum of configured value
                            state.dynamic_threshold = max(
                                max_noise * 2.5,
                                avg_noise * 3.0,
                                ENERGY_THRESHOLD
                            )
                            state.calibrating = False
                            logger.info(
                                f"Noise calibrated: avg={avg_noise:.0f}, "
                                f"max={max_noise:.0f}, "
                                f"speech threshold={state.dynamic_threshold:.0f}"
                            )
                            logger.info("Listening for speech...")
                        return  # Don't record calibration frames

                    # Phase 2: Waiting for speech / Recording
                    if LOG_AUDIO_LEVELS and state.frames_received % 50 == 0:
                        logger.debug(f"Energy: {energy:.0f} (threshold: {state.dynamic_threshold:.0f})")

                    # Detect speech onset (require 3 consecutive loud frames)
                    if not state.recording:
                        if energy > state.dynamic_threshold:
                            state.speech_frame_count += 1
                            if state.speech_frame_count >= 3:
                                state.recording = True
                                logger.info(f"Speech detected (energy {energy:.0f} > {state.dynamic_threshold:.0f})")
                                if on_recording_started:
                                    on_recording_started()
                        else:
                            state.speech_frame_count = 0
                        return  # Don't save pre-speech frames

                    # Phase 3: Recording speech
                    state.audio_frames.append(audio_data)

                    if energy > state.dynamic_threshold:
                        state.silence_duration = 0.0
                    else:
                        frame_duration = len(audio_data) / (GO2_MIC_SAMPLE_RATE * GO2_MIC_CHANNELS)
                        state.silence_duration += frame_duration

                        if state.silence_duration >= SILENCE_THRESHOLD_SECONDS:
                            logger.info("End of speech detected (silence)")
                            state.stream_ended.set()

            except Exception as e:
                logger.error(f"Error in audio frame handler: {e}")

        # Register the callback to receive audio frames
        conn.audio.add_track_callback(audio_frame_handler)

        # Wait for recording to complete or timeout
        try:
            await asyncio.wait_for(
                state.stream_ended.wait(),
                timeout=timeout_seconds
            )
        except asyncio.TimeoutError:
            if not state.recording:
                logger.info(f"No speech detected in {timeout_seconds} seconds")
                state.active = False
                conn.audio.switchAudioChannel(False)
                return None
            else:
                logger.warning(f"Recording timeout after {timeout_seconds} seconds")

        # Deactivate this callback so it stops processing frames
        state.active = False

        # Disable the microphone
        conn.audio.switchAudioChannel(False)
        logger.info("Go2 microphone disabled")

        if not state.audio_frames:
            logger.info("No speech audio captured")
            return None

        # Combine all frames into single audio data
        audio_data = np.concatenate(state.audio_frames)
        total_seconds = len(audio_data) / (GO2_MIC_SAMPLE_RATE * GO2_MIC_CHANNELS)
        logger.info(f"Recorded {total_seconds:.1f}s of speech ({len(audio_data)} samples)")

        # Skip very short recordings (likely noise blips)
        if total_seconds < 0.5:
            logger.info("Recording too short (< 0.5s), ignoring")
            return None

        # Downsample and convert to mono for Whisper API
        num_frames = len(audio_data) // GO2_MIC_CHANNELS
        audio_data_stereo = audio_data[:num_frames * GO2_MIC_CHANNELS].reshape(-1, GO2_MIC_CHANNELS)
        audio_mono = np.mean(audio_data_stereo, axis=1).astype(np.int16)
        audio_downsampled = audio_mono[::3]

        logger.info(f"Downsampled to {len(audio_downsampled)} samples at 16kHz mono")

        # Save to WAV bytes for Whisper API
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(WHISPER_CHANNELS)
            wav_file.setsampwidth(2)
            wav_file.setframerate(WHISPER_SAMPLE_RATE)
            wav_file.writeframes(audio_downsampled.tobytes())

        wav_bytes = wav_buffer.getvalue()
        logger.info(f"Created WAV file ({len(wav_bytes)} bytes) for Whisper API")

        # Optionally save to disk for debugging
        if SAVE_AUDIO_FILES:
            os.makedirs(AUDIO_FILES_DIR, exist_ok=True)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filepath = f"{AUDIO_FILES_DIR}/recorded_{timestamp}.wav"
            with open(filepath, 'wb') as f:
                f.write(wav_bytes)
            logger.info(f"Saved audio to {filepath}")

        return wav_bytes

    except Exception as e:
        logger.error(f"Error during recording: {e}")
        conn.audio.switchAudioChannel(False)
        raise


# ────────────────────────────────────────────────────────────────────────────────
# Speech-to-Text via OpenAI Whisper API
# ────────────────────────────────────────────────────────────────────────────────

async def transcribe_audio(audio_bytes: bytes) -> Optional[str]:
    """
    Send audio to OpenAI Whisper API for transcription.

    Args:
        audio_bytes: Audio data (WAV format, 16kHz mono)

    Returns:
        Transcribed text or None if transcription fails
    """
    try:
        logger.info(f"Sending {len(audio_bytes)} bytes to Whisper API...")

        # Create a file-like object for the OpenAI API
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = "command.wav"

        # Call Whisper API
        transcript = openai_client.audio.transcriptions.create(
            model=OPENAI_MODEL_STT,
            file=audio_file,
            language="en"
        )

        text = transcript.text.strip()
        logger.info(f"✓ Transcription: '{text}'")

        return text

    except Exception as e:
        logger.error(f"Whisper API error: {e}")
        return None


# ────────────────────────────────────────────────────────────────────────────────
# Text-to-Speech via OpenAI TTS API
# ────────────────────────────────────────────────────────────────────────────────

async def text_to_speech(text: str) -> Optional[bytes]:
    """
    Generate speech audio from text using OpenAI TTS API.

    The API returns MP3 audio at 24kHz, which we keep as-is for uploading
    to the Go2's AudioHub.

    Args:
        text: Text to convert to speech

    Returns:
        Audio bytes (MP3 format) or None if TTS fails
    """
    try:
        logger.info(f"Generating TTS audio for: '{text[:100]}...'")

        # Call TTS API
        speech = openai_client.audio.speech.create(
            model=OPENAI_MODEL_TTS,
            voice=OPENAI_VOICE,
            input=text,
            speed=OPENAI_TTS_SPEED
        )

        # The response content is MP3 audio
        audio_bytes = speech.content
        logger.info(f"✓ Generated {len(audio_bytes)} bytes of TTS audio (MP3)")

        # Optionally save to disk for debugging
        if SAVE_AUDIO_FILES:
            os.makedirs(AUDIO_FILES_DIR, exist_ok=True)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filepath = f"{AUDIO_FILES_DIR}/tts_{timestamp}.mp3"
            with open(filepath, 'wb') as f:
                f.write(audio_bytes)
            logger.info(f"Saved TTS audio to {filepath}")

        return audio_bytes

    except Exception as e:
        logger.error(f"TTS API error: {e}")
        return None


# ────────────────────────────────────────────────────────────────────────────────
# Audio Playback on Go2 Speaker
# ────────────────────────────────────────────────────────────────────────────────

async def play_audio_on_go2(
    conn: UnitreeWebRTCConnection,
    audio_bytes: bytes,
    filename_hint: str = "fido_response"
) -> bool:
    """
    Upload audio to Go2 and play through the built-in speaker.

    Process:
    1. Save audio bytes to a temporary WAV file
    2. Create WebRTCAudioHub instance
    3. Upload the WAV file to Go2's AudioHub
    4. Play the audio by UUID

    Note: The Go2 AudioHub requires WAV format. TTS audio (MP3) is converted.

    Args:
        conn: Connected UnitreeWebRTCConnection object
        audio_bytes: Audio data (MP3 or WAV)
        filename_hint: Filename hint for the audio (used in Go2 AudioHub)

    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info(f"Playing {len(audio_bytes)} bytes on Go2 speaker...")

        # Create temporary file for audio
        import tempfile
        temp_dir = tempfile.gettempdir()

        # Determine file format
        is_mp3 = audio_bytes[:3] == b'ID3' or audio_bytes[:2] == b'\xFF\xFB'
        file_ext = ".mp3" if is_mp3 else ".wav"
        temp_path = f"{temp_dir}/{filename_hint}{file_ext}"

        # Save audio to temporary file
        with open(temp_path, 'wb') as f:
            f.write(audio_bytes)
        logger.info(f"Saved audio to temporary file: {temp_path}")

        # Create AudioHub instance
        audio_hub = WebRTCAudioHub(conn, logger)

        # Upload the audio file
        logger.info("Uploading audio to Go2 AudioHub...")
        await audio_hub.upload_audio_file(temp_path)
        logger.info("✓ Audio uploaded successfully")

        # Get the list of uploaded files to find the UUID
        response = await audio_hub.get_audio_list()

        if response and isinstance(response, dict):
            try:
                data_str = response.get('data', {}).get('data', '{}')
                audio_list = json.loads(data_str).get('audio_list', [])

                # Find the file we just uploaded by matching the custom name
                custom_name = filename_hint
                matching_audio = next(
                    (audio for audio in audio_list if audio.get('CUSTOM_NAME') == custom_name),
                    None
                )

                if matching_audio:
                    uuid = matching_audio['UNIQUE_ID']
                    logger.info(f"Found uploaded audio with UUID: {uuid}")

                    # Play the audio
                    logger.info("Playing audio on Go2 speaker...")
                    await audio_hub.play_by_uuid(uuid)
                    logger.info("✓ Audio playback started")

                    # Clean up temporary file
                    import os
                    try:
                        os.remove(temp_path)
                    except:
                        pass

                    return True
                else:
                    logger.warning(f"Could not find uploaded audio file: {custom_name}")
                    return False

            except Exception as e:
                logger.error(f"Error parsing audio list: {e}")
                return False
        else:
            logger.error("Failed to get audio list from Go2")
            return False

    except Exception as e:
        logger.error(f"Error playing audio on Go2: {e}")
        return False


# ────────────────────────────────────────────────────────────────────────────────
# Main Voice Command Flow
# ────────────────────────────────────────────────────────────────────────────────

async def voice_command_flow(
    conn: UnitreeWebRTCConnection,
    command_handler: Callable[[str], str]
) -> Optional[str]:
    """
    Complete voice command flow:
    1. Record audio from Go2 mic
    2. Transcribe using Whisper API
    3. Route command and get response text
    4. Generate TTS audio
    5. Play audio on Go2 speaker

    Args:
        conn: Connected UnitreeWebRTCConnection object
        command_handler: Function to process transcribed text and return response

    Returns:
        The response text that was played, or None if flow failed
    """
    try:
        # Step 1: Record audio
        logger.info("Starting voice command recording...")
        audio_bytes = await record_command(
            conn,
            on_recording_started=lambda: logger.info("Recording started!")
        )

        if not audio_bytes:
            logger.warning("No audio recorded")
            return None

        # Step 2: Transcribe
        transcribed_text = await transcribe_audio(audio_bytes)
        if not transcribed_text:
            logger.warning("Transcription failed")
            return None

        # Step 3: Route command and get response
        response_text = command_handler(transcribed_text)
        logger.info(f"Generated response: '{response_text}'")

        # Step 4: Generate TTS
        tts_audio = await text_to_speech(response_text)
        if not tts_audio:
            logger.warning("TTS generation failed")
            return None

        # Step 5: Play on Go2 speaker
        await asyncio.sleep(0.5)  # Brief pause before speaking
        success = await play_audio_on_go2(conn, tts_audio)

        if success:
            logger.info("✓ Voice command flow completed successfully")
            return response_text
        else:
            logger.warning("Audio playback failed")
            return None

    except Exception as e:
        logger.error(f"Error in voice command flow: {e}")
        return None


if __name__ == "__main__":
    print("Voice Module for Fido Home Companion")
    print("This module is used by voice_bot.py")
