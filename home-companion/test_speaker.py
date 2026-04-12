"""
Quick speaker test for Go2.

Generates a 2-second 440Hz tone at 44100Hz, uploads it to AudioHub,
and plays it. If you hear a beep, the speaker works.

Usage (on Jetson):
    python3 test_speaker.py

Make sure voice_bot.py is NOT running first (only one WebRTC session allowed):
    pkill -f voice_bot.py
"""

import asyncio
import json
import logging
import math
import os
import struct
import sys
import time
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from unitree_webrtc_connect import UnitreeWebRTCConnection
from unitree_webrtc_connect import WebRTCConnectionMethod
from unitree_webrtc_connect.webrtc_audiohub import WebRTCAudioHub

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

GO2_IP = "192.168.123.161"


def generate_test_tone(filepath, freq=440, duration=2.0, sample_rate=44100):
    """Generate a simple sine wave WAV file."""
    n_samples = int(sample_rate * duration)
    amplitude = 20000

    with wave.open(filepath, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        frames = b''
        for i in range(n_samples):
            sample = int(amplitude * math.sin(2 * math.pi * freq * i / sample_rate))
            frames += struct.pack('<h', sample)

        wf.writeframes(frames)

    size = os.path.getsize(filepath)
    logger.info(f"Generated test tone: {filepath} ({size} bytes, {sample_rate}Hz, {duration}s)")


async def test_speaker():
    # Step 1: Generate test tone
    tone_path = "/tmp/go2_speaker_test.wav"
    generate_test_tone(tone_path)

    # Step 2: Connect to Go2 (matching how voice_bot.py does it)
    logger.info(f"Connecting to Go2 at {GO2_IP}...")
    conn = UnitreeWebRTCConnection(
        connectionMethod=WebRTCConnectionMethod.LocalSTA,
        ip=GO2_IP
    )
    await conn.connect()
    logger.info("WebRTC connection established")

    # Give data channel time to be ready
    await asyncio.sleep(3)

    # Step 3: Create AudioHub and clean up old test entries
    audio_hub = WebRTCAudioHub(conn, logger)

    try:
        response = await audio_hub.get_audio_list()
        if response and isinstance(response, dict):
            data_str = response.get('data', {}).get('data', '{}')
            audio_list = json.loads(data_str).get('audio_list', [])
            logger.info(f"Current AudioHub entries: {len(audio_list)}")
            for entry in audio_list:
                name = entry.get('CUSTOM_NAME', '?')
                uid = entry.get('UNIQUE_ID', '?')
                logger.info(f"  - {name} ({uid})")
                if name.startswith('speaker_test'):
                    logger.info(f"    Deleting old test entry...")
                    await audio_hub.delete_record(uid)
                    await asyncio.sleep(0.5)
    except Exception as e:
        logger.warning(f"Could not list/clean audio: {e}")

    # Step 4: Upload the test tone
    test_name = f"speaker_test_{int(time.time() * 1000)}"
    named_path = f"/tmp/{test_name}.wav"
    os.rename(tone_path, named_path)

    logger.info(f"Uploading test tone as '{test_name}'...")
    await audio_hub.upload_audio_file(named_path)
    logger.info("Upload complete.")
    await asyncio.sleep(1)

    # Step 5: Find it and play
    response = await audio_hub.get_audio_list()
    if response and isinstance(response, dict):
        data_str = response.get('data', {}).get('data', '{}')
        audio_list = json.loads(data_str).get('audio_list', [])

        matching = next(
            (a for a in audio_list if a.get('CUSTOM_NAME') == test_name),
            None
        )

        if matching:
            uuid = matching['UNIQUE_ID']
            logger.info(f"Found test tone: UUID={uuid}")
            logger.info(">>> PLAYING NOW - you should hear a 2-second beep <<<")
            result = await audio_hub.play_by_uuid(uuid)
            logger.info(f"Play result: {result}")
            await asyncio.sleep(4)
        else:
            logger.error(f"Test tone '{test_name}' not found in AudioHub!")
            logger.error(f"Available entries: {[a.get('CUSTOM_NAME') for a in audio_list]}")
    else:
        logger.error("Failed to get audio list")

    # Cleanup
    try:
        os.remove(named_path)
    except:
        pass

    logger.info("Test complete. Did you hear the beep?")


if __name__ == "__main__":
    asyncio.run(test_speaker())
