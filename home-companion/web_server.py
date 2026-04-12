"""
Fido Home Companion Web Server

Serves the family control PWA and handles API requests to control the robot.
Runs on the Jetson Orin NX, accessible from any device on the home WiFi.

Usage:
    python web_server.py                    # default port 8080
    python web_server.py --port 9000        # custom port
    FIDO_MEDIA_DIR=~/fido/media python web_server.py

Endpoints:
    GET  /                  - Serves the PWA (index.html)
    GET  /manifest.json     - PWA manifest
    POST /api/trick         - Execute a trick  { "sport_id": 1022 }
    POST /api/routine       - Run a routine    { "name": "ymca" }
    POST /api/sound         - Play a sound     { "file": "drumroll.mp3" }
    POST /api/move          - Joystick move    { "vx": 0.5, "vy": 0, "vyaw": 0 }
    POST /api/setting       - Change setting   { "key": "volume", "value": 70 }
    POST /api/party         - Toggle party mode
    GET  /api/status        - Robot connection status
    GET  /api/sounds        - List available sound files
"""

import asyncio
import json
import logging
import os
import random
import signal
import subprocess
import sys
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

# ── Config ────────────────────────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = int(os.environ.get("FIDO_PORT", 8080))
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
MEDIA_DIR = os.environ.get(
    "FIDO_MEDIA_DIR",
    os.path.join(os.path.dirname(__file__), "..", "media")
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("fido-web")


# ── Robot Connection (WebRTC) ─────────────────────────────────────────────────
# The Go2 communicates via WebRTC. We maintain a persistent connection and
# an asyncio event loop on a background thread for async SDK calls.

_go2_connection = None
_media_player = None
_choreography_engine = None
_event_loop = None
_loop_thread = None
_party_mode = False
_party_thread = None

# Tricks used in party mode (fun, crowd-pleasing ones)
PARTY_TRICKS = [1016, 1022, 1023, 1033, 1029, 1036, 1031, 1032,
                1030, 1044, 1301, 1302, 1304, 1305, 1020, 1028]


def _start_event_loop():
    """Run an asyncio event loop on a background thread for robot commands."""
    global _event_loop
    _event_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_event_loop)
    _event_loop.run_forever()


def _run_async(coro):
    """Run an async coroutine on the background event loop. Returns the result."""
    if _event_loop is None or not _event_loop.is_running():
        return None
    future = asyncio.run_coroutine_threadsafe(coro, _event_loop)
    try:
        return future.result(timeout=10)
    except Exception as e:
        logger.error(f"Async call failed: {e}")
        return None


async def _connect_to_robot():
    """Establish WebRTC connection to the Go2."""
    global _go2_connection, _media_player, _choreography_engine
    try:
        from voice_module import connect_to_go2, ensure_connection
        from media_player import MediaPlayer
        from choreography import ChoreographyEngine

        logger.info("Connecting to Go2 via WebRTC...")
        _go2_connection = await connect_to_go2()
        logger.info("Connected to Go2!")

        # Initialize media player
        _media_player = MediaPlayer(_go2_connection)
        _media_player.ensure_media_dir()
        songs = _media_player.list_songs()
        logger.info(f"Media player ready. Songs: {songs}")

        # Initialize choreography engine
        _choreography_engine = ChoreographyEngine(
            sport_command_fn=_execute_sport_async,
            speak_fn=_speak_async,
            media_player=_media_player,
        )
        logger.info("Choreography engine ready")

        return True
    except ImportError as e:
        logger.warning(f"Robot SDK not available (running off-robot): {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to connect to robot: {e}")
        return False


async def _ensure_connected():
    """Re-establish connection if it dropped."""
    global _go2_connection
    try:
        from voice_module import ensure_connection
        _go2_connection = await ensure_connection(_go2_connection)
        if _media_player:
            _media_player.update_connection(_go2_connection)
    except Exception as e:
        logger.error(f"Reconnect failed: {e}")


async def _execute_sport_async(sport_id: int):
    """Send a sport command to the Go2 via WebRTC."""
    try:
        from unitree_webrtc_connect import RTC_TOPIC
        await _ensure_connected()
        pub_sub = _go2_connection.datachannel.pub_sub
        response = await pub_sub.publish_request_new(
            RTC_TOPIC["SPORT_MOD"],
            {"api_id": sport_id}
        )
        logger.info(f"Sport command {sport_id}: {response}")
        return response
    except Exception as e:
        logger.error(f"Sport command {sport_id} failed: {e}")
        return None


async def _execute_move_async(vx: float, vy: float, vyaw: float):
    """Send a single Move command (joystick tick)."""
    try:
        from unitree_webrtc_connect import RTC_TOPIC, SPORT_CMD
        await _ensure_connected()
        pub_sub = _go2_connection.datachannel.pub_sub
        await pub_sub.publish_request_new(
            RTC_TOPIC["SPORT_MOD"],
            {
                "api_id": SPORT_CMD["Move"],
                "parameter": json.dumps({"x": vx, "y": vy, "z": vyaw})
            }
        )
    except Exception as e:
        logger.error(f"Move failed: {e}")


async def _speak_async(text: str):
    """TTS through the Go2 speaker."""
    try:
        from voice_module import text_to_speech, play_audio_on_go2
        await _ensure_connected()
        tts_audio = await text_to_speech(text)
        if tts_audio and _go2_connection:
            await play_audio_on_go2(_go2_connection, tts_audio)
    except Exception as e:
        logger.error(f"Speak failed: {e}")


async def _set_led_color_async(color: str):
    """Set the Go2 face LED color via VUI topic."""
    try:
        from unitree_webrtc_connect import RTC_TOPIC
        await _ensure_connected()
        pub_sub = _go2_connection.datachannel.pub_sub
        await pub_sub.publish_request_new(
            RTC_TOPIC["VUI"],
            {"api_id": 1003, "parameter": json.dumps({"color": color})}
        )
        logger.info(f"LED color set to {color}")
    except Exception as e:
        logger.error(f"LED color failed: {e}")


async def _set_obstacle_avoidance_async(enabled: bool):
    """Toggle obstacle avoidance via the dedicated topic."""
    try:
        from unitree_webrtc_connect import RTC_TOPIC
        await _ensure_connected()
        pub_sub = _go2_connection.datachannel.pub_sub
        api_id = 1 if enabled else 0
        await pub_sub.publish_request_new(
            RTC_TOPIC["OBSTACLES_AVOID"],
            {"api_id": api_id}
        )
        logger.info(f"Obstacle avoidance: {'ON' if enabled else 'OFF'}")
    except Exception as e:
        logger.error(f"Obstacle avoidance toggle failed: {e}")


async def _run_routine_async(name: str):
    """Run a choreographed routine (YMCA, Yakko's, Hamilton)."""
    if _choreography_engine is None:
        return False
    try:
        routine_map = {
            "ymca": "YMCA",
            "yakkos": "Yakko's World",
            "hamilton": "Hamilton",
        }
        routine_name = routine_map.get(name)
        if routine_name:
            await _choreography_engine.perform(routine_name)
            return True
        return False
    except Exception as e:
        logger.error(f"Routine '{name}' failed: {e}")
        return False


async def _play_sound_async(filename: str):
    """Play a sound file through the media player."""
    if _media_player is None:
        return False
    try:
        await _media_player.play(filename)
        return True
    except Exception as e:
        logger.error(f"Sound '{filename}' failed: {e}")
        return False


# ── Synchronous API Functions (called from HTTP handler thread) ───────────────

def is_connected() -> bool:
    return _go2_connection is not None


def execute_trick(sport_id: int) -> dict:
    """Send a sport command to the robot."""
    if not is_connected():
        logger.info(f"[SIM] Trick {sport_id}")
        return {"ok": True, "simulated": True, "sport_id": sport_id}
    _run_async(_execute_sport_async(sport_id))
    return {"ok": True, "sport_id": sport_id}


def execute_move(vx: float, vy: float, vyaw: float) -> dict:
    """Send a joystick move command."""
    if not is_connected():
        logger.info(f"[SIM] Move vx={vx} vy={vy} vyaw={vyaw}")
        return {"ok": True, "simulated": True}
    _run_async(_execute_move_async(vx, vy, vyaw))
    return {"ok": True}


def run_routine(name: str) -> dict:
    """Start a choreographed routine in the background."""
    if not is_connected():
        logger.info(f"[SIM] Routine: {name}")
        return {"ok": True, "simulated": True, "routine": name}
    # Run routine in background (they take minutes)
    threading.Thread(
        target=lambda: _run_async(_run_routine_async(name)),
        daemon=True,
    ).start()
    return {"ok": True, "routine": name}


def play_sound(filename: str) -> dict:
    """Play a sound file from the media directory."""
    path = os.path.join(MEDIA_DIR, filename)
    if not os.path.exists(path):
        return {"ok": False, "error": f"File not found: {filename}"}
    if not is_connected():
        logger.info(f"[SIM] Sound: {filename}")
        return {"ok": True, "simulated": True, "file": filename}
    threading.Thread(
        target=lambda: _run_async(_play_sound_async(filename)),
        daemon=True,
    ).start()
    return {"ok": True, "file": filename}


def list_sounds() -> list:
    """List available sound files in media directory."""
    if not os.path.exists(MEDIA_DIR):
        return []
    extensions = {".mp3", ".m4a", ".wav", ".ogg"}
    return sorted(
        f for f in os.listdir(MEDIA_DIR)
        if os.path.splitext(f)[1].lower() in extensions
    )


def set_setting(key: str, value) -> dict:
    """Apply a robot setting."""
    if not is_connected():
        logger.info(f"[SIM] Setting {key} = {value}")
        return {"ok": True, "simulated": True, "key": key, "value": value}

    if key == "volume":
        # Use amixer on the Jetson to set volume (0-100)
        try:
            vol = max(0, min(100, int(value)))
            subprocess.run(
                ["amixer", "sset", "Master", f"{vol}%"],
                capture_output=True, timeout=5
            )
            logger.info(f"Volume set to {vol}%")
            return {"ok": True, "key": key, "value": vol}
        except Exception as e:
            logger.error(f"Volume failed: {e}")
            return {"ok": False, "error": str(e)}

    elif key == "obstacle_avoidance":
        _run_async(_set_obstacle_avoidance_async(bool(value)))
        return {"ok": True, "key": key, "value": value}

    elif key == "mode":
        # Map mode names to sport commands
        mode_cmds = {
            "normal": 1004,   # StandUp (back to normal)
            "stairs": 1019,   # ContinuousGait (good for stairs)
            "fast": 1015,     # SpeedLevel
            "locked": 1001,   # Damp (go limp / emergency stop)
        }
        cmd = mode_cmds.get(value)
        if cmd:
            _run_async(_execute_sport_async(cmd))
        return {"ok": True, "key": key, "value": value}

    elif key == "led_color":
        _run_async(_set_led_color_async(str(value)))
        return {"ok": True, "key": key, "value": value}

    elif key == "body_height":
        # BodyHeight command (1013) with height parameter
        try:
            from unitree_webrtc_connect import RTC_TOPIC, SPORT_CMD
            async def _set_height():
                await _ensure_connected()
                pub_sub = _go2_connection.datachannel.pub_sub
                await pub_sub.publish_request_new(
                    RTC_TOPIC["SPORT_MOD"],
                    {
                        "api_id": SPORT_CMD["BodyHeight"],
                        "parameter": json.dumps({"data": float(value) / 100.0})
                    }
                )
            _run_async(_set_height())
        except ImportError:
            logger.info(f"[SIM] Body height = {value}")
        return {"ok": True, "key": key, "value": value}

    return {"ok": False, "error": f"Unknown setting: {key}"}


def toggle_party_mode() -> dict:
    """Toggle party mode: random tricks on a timer with music."""
    global _party_mode, _party_thread
    _party_mode = not _party_mode
    logger.info(f"Party mode: {'ON' if _party_mode else 'OFF'}")

    if _party_mode and _party_thread is None:
        def party_loop():
            global _party_mode, _party_thread
            logger.info("Party mode started!")
            # Play a song if connected
            if is_connected():
                _run_async(_play_sound_async("ymca.m4a"))
            while _party_mode:
                trick = random.choice(PARTY_TRICKS)
                if is_connected():
                    _run_async(_execute_sport_async(trick))
                else:
                    logger.info(f"[SIM] Party trick: {trick}")
                time.sleep(random.uniform(4, 8))
            logger.info("Party mode stopped")
            _party_thread = None

        _party_thread = threading.Thread(target=party_loop, daemon=True)
        _party_thread.start()

    return {"ok": True, "party_mode": _party_mode}


# ── HTTP Handler ──────────────────────────────────────────────────────────────

class FidoHandler(SimpleHTTPRequestHandler):
    """Serves static files and handles API requests."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/status":
            self._json_response({
                "connected": is_connected(),
                "party_mode": _party_mode,
                "sounds": list_sounds(),
            })
        elif path == "/api/sounds":
            self._json_response({"sounds": list_sounds()})
        elif path == "/manifest.json":
            manifest_path = os.path.join(STATIC_DIR, "manifest.json")
            if os.path.exists(manifest_path):
                self.send_response(200)
                self.send_header("Content-Type", "application/manifest+json")
                self.end_headers()
                with open(manifest_path, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404)
        else:
            if path == "/" or not path.startswith("/api"):
                self.path = "/index.html"
            super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._read_body()

        if path == "/api/trick":
            sport_id = body.get("sport_id")
            if sport_id is None:
                self._json_response({"ok": False, "error": "Missing sport_id"}, 400)
                return
            self._json_response(execute_trick(int(sport_id)))

        elif path == "/api/routine":
            name = body.get("name")
            if not name:
                self._json_response({"ok": False, "error": "Missing routine name"}, 400)
                return
            self._json_response(run_routine(name))

        elif path == "/api/sound":
            filename = body.get("file")
            if not filename:
                self._json_response({"ok": False, "error": "Missing file name"}, 400)
                return
            self._json_response(play_sound(filename))

        elif path == "/api/move":
            vx = float(body.get("vx", 0))
            vy = float(body.get("vy", 0))
            vyaw = float(body.get("vyaw", 0))
            self._json_response(execute_move(vx, vy, vyaw))

        elif path == "/api/party":
            self._json_response(toggle_party_mode())

        elif path == "/api/setting":
            key = body.get("key")
            value = body.get("value")
            if not key:
                self._json_response({"ok": False, "error": "Missing key"}, 400)
                return
            self._json_response(set_setting(key, value))

        else:
            self.send_error(404)

    def _read_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw)
        except Exception:
            return {}

    def _json_response(self, data: dict, status: int = 200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        msg = format % args
        if "/api/" in msg:
            logger.info(msg)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    global _loop_thread

    port = PORT
    if len(sys.argv) > 1 and sys.argv[1] == "--port":
        port = int(sys.argv[2])

    # Ensure directories exist
    os.makedirs(STATIC_DIR, exist_ok=True)
    os.makedirs(MEDIA_DIR, exist_ok=True)

    # Start background event loop for async robot commands
    _loop_thread = threading.Thread(target=_start_event_loop, daemon=True)
    _loop_thread.start()
    # Give the loop a moment to start
    time.sleep(0.1)

    # Try to connect to the robot (non-blocking, falls back to sim mode)
    connected = _run_async(_connect_to_robot())
    if connected:
        logger.info("Robot connected! All commands are live.")
    else:
        logger.info("Robot not connected. Running in simulation mode.")
        logger.info("  (Tricks will log but not execute. PWA works normally.)")

    # Start HTTP server
    server = HTTPServer((HOST, port), FidoHandler)
    logger.info(f"Fido Home Companion running on http://{HOST}:{port}")
    logger.info(f"Media directory: {os.path.abspath(MEDIA_DIR)}")
    logger.info(f"Open on your phone: http://<jetson-ip>:{port}")

    def shutdown(sig, frame):
        logger.info("Shutting down...")
        global _party_mode
        _party_mode = False
        if _event_loop:
            _event_loop.call_soon_threadsafe(_event_loop.stop)
        server.shutdown()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        logger.info("Server stopped.")


if __name__ == "__main__":
    main()
