"""
Showtime Module -- Fido's secret choreographed performance.

Trigger: "showtime" (voice or Slack)
What happens: Fido plays the AAE company song and performs a full
choreographed dance routine synced to the music. The routine runs
for the full duration of the song (~4 min).

This command is intentionally hidden from /dog help, /dog tricks,
and all public command lists. It's an easter egg.

Authentication:
- Voice: responds to "showtime" -- Greg-only by convention (future:
  speaker ID verification when voice pipeline is built)
- Slack: responds to the secret phrase from anyone who knows it

When the robot is not connected, runs in simulation mode and logs
what WOULD happen.
"""

import os
import time
import threading
import subprocess

# ── Config ─────────────────────────────────────────────────────────────────
ROBOT_CONNECTED = os.getenv("ROBOT_CONNECTED", "false").lower() == "true"
SONG_PATH = os.path.join(os.path.dirname(__file__), "aae-song.mp3")
SONG_DURATION = 245  # seconds (4:05)

# ── SDK access (shared with tricks_module) ─────────────────────────────────
_sport_client = None


def _get_sport_client():
    """Lazily initialize the Unitree SDK sport client."""
    global _sport_client
    if _sport_client is not None:
        return _sport_client

    if not ROBOT_CONNECTED:
        return None

    try:
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.go2.sport.sport_client import SportClient

        ChannelFactoryInitialize(0, "enp2s0")
        _sport_client = SportClient()
        _sport_client.SetTimeout(5.0)
        _sport_client.Init()
        return _sport_client
    except Exception:
        return None


def _do_move(method_name, label=""):
    """Execute a single SDK move. In sim mode, just log it."""
    if not ROBOT_CONNECTED:
        print(f"  [Showtime SIM] {label or method_name}")
        return

    client = _get_sport_client()
    if client is None:
        return

    try:
        func = getattr(client, method_name, None)
        if func:
            func()
    except Exception as e:
        print(f"  [Showtime] Move failed ({method_name}): {e}")


# ── The Choreography ───────────────────────────────────────────────────────
# Each entry: (seconds_from_start, sdk_method, human_label)
# Designed for a ~4 min song. Moves are spaced to give the robot time to
# complete each one before starting the next. The Go2's built-in moves
# take roughly 3-8 seconds each.
#
# Structure:
#   0:00 - 0:15   Intro / entrance (wave, stand tall)
#   0:15 - 1:00   Warm-up moves (stretch, bow, simple dance)
#   1:00 - 2:00   Main routine (dances, jumps, energy builds)
#   2:00 - 3:00   Show-off section (flips, handstand, pounce)
#   3:00 - 3:45   Cool-down / groove (more dances, roll)
#   3:45 - 4:05   Finale (bow, heart, sit)

CHOREOGRAPHY = [
    # ── Intro ──
    (0,    "StandUp",     "Stand tall, here we go"),
    (3,    "Hello",       "Wave to the crowd"),
    (8,    "Stretch",     "Big stretch, warming up"),

    # ── Warm-up ──
    (16,   "Dance1",      "First dance groove"),
    (26,   "Scrape",      "Take a bow"),
    (32,   "Dance2",      "Second dance move"),
    (42,   "FingerHeart", "Heart for the audience"),

    # ── Main routine ──
    (50,   "Dance3",      "Dance 3, building energy"),
    (60,   "FrontJump",   "Jump forward"),
    (66,   "Dance4",      "Dance 4, full groove"),
    (76,   "Dance1",      "Back to dance 1, remix"),
    (86,   "FrontPounce", "Pounce"),
    (92,   "Dance2",      "Dance 2 again, crowd's into it"),

    # ── Show-off section ──
    (102,  "Stretch",     "Quick stretch before the big moves"),
    (108,  "FrontFlip",   "FRONT FLIP"),
    (118,  "Dance3",      "Dance it off"),
    (128,  "HandStand",   "Handstand, showing off"),
    (138,  "Dance4",      "Keep the groove going"),
    (148,  "BackFlip",    "BACK FLIP"),
    (158,  "Dance1",      "Dance 1, victory lap"),

    # ── Cool-down groove ──
    (168,  "Dance2",      "Smooth dance 2"),
    (178,  "Wallow",      "Roll around, having fun"),
    (186,  "StandUp",     "Back on feet"),
    (190,  "Dance3",      "Dance 3, winding down"),
    (200,  "Dance4",      "Last big dance"),
    (210,  "Dance1",      "One more groove"),

    # ── Finale ──
    (220,  "FingerHeart", "Heart for the crowd"),
    (228,  "Scrape",      "Final bow"),
    (236,  "Hello",       "Wave goodbye"),
    (242,  "Sit",         "Sit, performance complete"),
]


def _play_audio():
    """Play the song through the robot's speaker (or local speaker in dev)."""
    if not os.path.exists(SONG_PATH):
        print(f"[Showtime] Song not found at {SONG_PATH}")
        return

    try:
        if ROBOT_CONNECTED:
            # On the Jetson, use aplay or mpv
            subprocess.Popen(
                ["mpv", "--no-video", "--really-quiet", SONG_PATH],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            # Dev mode: try to play locally, or just log
            print(f"[Showtime SIM] Playing song: {SONG_PATH}")
            try:
                subprocess.Popen(
                    ["mpv", "--no-video", "--really-quiet", SONG_PATH],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                print("[Showtime SIM] mpv not found, skipping audio playback")
    except Exception as e:
        print(f"[Showtime] Audio playback error: {e}")


def _run_choreography():
    """Execute the full choreography sequence with timing."""
    start = time.time()

    for cue_time, method, label in CHOREOGRAPHY:
        # Wait until it's time for this move
        elapsed = time.time() - start
        wait = cue_time - elapsed
        if wait > 0:
            time.sleep(wait)

        _do_move(method, label)

    # Wait for song to finish after last move
    elapsed = time.time() - start
    remaining = SONG_DURATION - elapsed
    if remaining > 0:
        time.sleep(remaining)


def _perform():
    """Run audio and choreography simultaneously."""
    audio_thread = threading.Thread(target=_play_audio, daemon=True)
    choreo_thread = threading.Thread(target=_run_choreography)

    audio_thread.start()
    choreo_thread.start()

    # Wait for choreography to finish (audio thread is daemon, will stop with it)
    choreo_thread.join()


# ── Public API ─────────────────────────────────────────────────────────────

# Flag to prevent overlapping performances
_performing = False
_perform_lock = threading.Lock()


def is_showtime_trigger(text_lower):
    """Check if the text is the secret showtime trigger."""
    triggers = ["showtime", "show time", "it's showtime", "its showtime"]
    return any(t == text_lower.strip() or text_lower.strip().endswith(t) for t in triggers)


def start_performance():
    """
    Kick off the full song + dance performance.

    Returns a dict matching the same format as tricks_module.do_trick()
    so it plugs into smart_route() seamlessly.
    """
    global _performing

    with _perform_lock:
        if _performing:
            return {
                "success": False,
                "message": "I'm already performing! Give me a minute to finish.",
                "trick_name": "Showtime",
                "executed": False,
            }
        _performing = True

    def _run():
        global _performing
        try:
            _perform()
        finally:
            with _perform_lock:
                _performing = False

    # Run the performance in a background thread so Slack/voice isn't blocked
    threading.Thread(target=_run, daemon=True).start()

    mode = "" if ROBOT_CONNECTED else "\n_(Simulation mode: robot not connected)_"

    return {
        "success": True,
        "message": (
            "🎤🐕 **SHOWTIME!**\n\n"
            "Fido is performing the AAE anthem with a full choreographed routine. "
            "Stand back and enjoy the show! (4 minutes of pure talent.)"
            f"{mode}"
        ),
        "trick_name": "Showtime",
        "executed": True,
    }
