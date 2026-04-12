"""
Local MP3 Playback Engine for Fido

Plays MP3 files stored on the Jetson through the Go2's speaker.
No internet required. Supports two playback methods:

1. Go2 AudioHub (default): Upload to robot, play through built-in speaker
2. mpv fallback: Play through Jetson's local audio output

All song files live in the ~/fido/media/ directory on the Jetson.

Usage:
    player = MediaPlayer(go2_connection)
    await player.play("ymca.mp3")               # plays from media dir
    await player.play("ymca.mp3", duration=90)   # stop after 90 seconds
    player.stop()                                 # stop immediately
"""

import asyncio
import logging
import os
import subprocess
import threading
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Default media directory on the Jetson
MEDIA_DIR = os.environ.get(
    "FIDO_MEDIA_DIR",
    os.path.join(os.path.expanduser("~"), "fido", "media")
)


class MediaPlayer:
    """
    Plays local MP3 files through the Go2 speaker or Jetson audio output.

    Supports concurrent playback with choreography by running audio
    in a background thread/task.
    """

    def __init__(self, go2_connection=None, media_dir: str = None):
        self.go2_connection = go2_connection
        self.media_dir = media_dir or MEDIA_DIR
        self._current_process: Optional[subprocess.Popen] = None
        self._playing = False
        self._play_lock = threading.Lock()

    def update_connection(self, new_connection):
        """Update the Go2 WebRTC connection reference.

        Call this after reconnecting so the media player uses the
        fresh connection instead of a stale/dead one.
        """
        self.go2_connection = new_connection

    @property
    def is_playing(self) -> bool:
        return self._playing

    def get_song_path(self, filename: str) -> Optional[str]:
        """
        Resolve a song filename to its full path.

        Checks for the file in the media directory. Accepts both
        bare filenames ("ymca.mp3") and full paths.

        Returns None if the file doesn't exist.
        """
        # If it's already an absolute path, use it directly
        if os.path.isabs(filename):
            return filename if os.path.exists(filename) else None

        path = os.path.join(self.media_dir, filename)
        if os.path.exists(path):
            return path

        # Try without extension
        for ext in [".mp3", ".m4a", ".wav", ".ogg"]:
            test_path = os.path.join(self.media_dir, filename + ext)
            if os.path.exists(test_path):
                return test_path

        return None

    def list_songs(self) -> list:
        """List all audio files in the media directory."""
        if not os.path.exists(self.media_dir):
            return []

        extensions = {".mp3", ".m4a", ".wav", ".ogg"}
        songs = []
        for f in os.listdir(self.media_dir):
            if Path(f).suffix.lower() in extensions:
                songs.append(f)
        return sorted(songs)

    async def play_on_go2(self, file_path: str, duration: int = None) -> bool:
        """
        Play an audio file through the Go2's built-in speaker via AudioHub.

        Args:
            file_path: Full path to the audio file
            duration: Optional max duration in seconds

        Returns:
            True if playback started successfully
        """
        if not self.go2_connection:
            logger.warning("No Go2 connection, falling back to local playback")
            return await self.play_local(file_path, duration)

        try:
            from voice_module import play_audio_on_go2, ensure_connection

            # Make sure the WebRTC connection is still alive (it may have
            # dropped during TTS/API calls earlier in the performance)
            self.go2_connection = await ensure_connection(self.go2_connection)

            # Read the file
            with open(file_path, "rb") as f:
                audio_bytes = f.read()

            filename = Path(file_path).stem
            logger.info(f"Playing '{filename}' on Go2 speaker ({len(audio_bytes)} bytes)")

            success = await play_audio_on_go2(
                self.go2_connection, audio_bytes, filename_hint=filename
            )
            if success:
                self._playing = True
                # If duration is set, schedule a stop
                if duration:
                    asyncio.get_event_loop().call_later(duration, self.stop)
            return success

        except Exception as e:
            logger.error(f"Go2 AudioHub playback failed: {e}")
            logger.info("Falling back to local mpv playback")
            return await self.play_local(file_path, duration)

    async def play_local(self, file_path: str, duration: int = None) -> bool:
        """
        Play an audio file locally on the Jetson.

        Tries ffplay first (most reliable), falls back to mpv, then gst-play.

        Args:
            file_path: Full path to the audio file
            duration: Optional max duration in seconds

        Returns:
            True if playback started successfully
        """
        with self._play_lock:
            if self._playing:
                logger.warning("Already playing audio, stopping current track")
                self.stop()

        # Try ffplay first (available on Jetson)
        try:
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]

            if duration:
                cmd.extend(["-t", str(duration)])

            cmd.append(file_path)

            logger.info(f"Playing '{Path(file_path).name}' via ffplay (duration={duration}s)")

            self._current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._playing = True
            return True

        except FileNotFoundError:
            logger.info("ffplay not found, trying mpv...")

        # Fallback to mpv
        try:
            cmd = ["mpv", "--no-video", "--really-quiet"]

            if duration:
                cmd.append(f"--end={duration}")

            cmd.append(file_path)

            logger.info(f"Playing '{Path(file_path).name}' via mpv (duration={duration}s)")

            self._current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._playing = True
            return True

        except FileNotFoundError:
            logger.info("mpv not found, trying gst-play...")

        # Fallback to gst-play
        try:
            cmd = ["gst-play-1.0"]
            cmd.append(file_path)

            logger.info(f"Playing '{Path(file_path).name}' via gst-play")

            self._current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._playing = True
            return True

        except FileNotFoundError:
            logger.error("No audio player found (tried ffplay, mpv, gst-play)")
            return False

        except Exception as e:
            logger.error(f"Local playback failed: {e}")
            return False

    async def play(
        self,
        filename: str,
        duration: int = None,
        method: str = "local"
    ) -> bool:
        """
        Play a song from the media directory.

        Args:
            filename: Song filename (e.g. "ymca.mp3")
            duration: Optional max playback duration in seconds
            method: "go2" for AudioHub, "local" for mpv (default)

        Returns:
            True if playback started
        """
        file_path = self.get_song_path(filename)
        if not file_path:
            logger.error(f"Song not found: {filename}")
            logger.info(f"Media directory: {self.media_dir}")
            logger.info(f"Available songs: {self.list_songs()}")
            return False

        if method == "go2":
            return await self.play_on_go2(file_path, duration)
        else:
            return await self.play_local(file_path, duration)

    def stop(self):
        """Stop the currently playing audio."""
        with self._play_lock:
            self._playing = False
            if self._current_process:
                try:
                    self._current_process.terminate()
                    self._current_process.wait(timeout=2)
                except Exception:
                    try:
                        self._current_process.kill()
                    except Exception:
                        pass
                self._current_process = None
                logger.info("Audio playback stopped")

    async def wait_for_finish(self):
        """Wait for the current track to finish playing."""
        if self._current_process:
            while self._current_process.poll() is None:
                await asyncio.sleep(0.1)
        self._playing = False

    def ensure_media_dir(self):
        """Create the media directory if it doesn't exist."""
        os.makedirs(self.media_dir, exist_ok=True)
        logger.info(f"Media directory ready: {self.media_dir}")
