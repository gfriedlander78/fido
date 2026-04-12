"""
Hamilton Surprise Module -- A choreographed performance of
"Alexander Hamilton" for Hannah Friedlander.

Secret command: "hamilton" (voice or Slack)
Trigger: Greg only, as a surprise for Hannah.

The dog delivers a personalized intro, plays ~90 seconds of the
opening track, performs a choreographed dance routine, and closes
with a Hamilton-themed line.

Audio: Requires hamilton.mp3 or hamilton.m4a in the media/ directory
(../media/ relative to this file, or ~/fido/media/ on the Jetson).
Purchase the track from Amazon Music or iTunes (~$1.29) and save it there.
The module will play the first ~90 seconds and fade.

HIDDEN: Not in /dog help or /dog tricks. Easter egg for Hannah.
"""

import os
import time
import threading
import subprocess

# ── Config ─────────────────────────────────────────────────────────────────
ROBOT_CONNECTED = os.getenv("ROBOT_CONNECTED", "false").lower() == "true"
# Look for hamilton audio in the media/ directory (consistent with other songs)
_MEDIA_DIR = os.environ.get(
    "FIDO_MEDIA_DIR",
    os.path.join(os.path.dirname(__file__), "..", "media")
)
SONG_PATH_MP3 = os.path.join(_MEDIA_DIR, "hamilton.mp3")
SONG_PATH_M4A = os.path.join(_MEDIA_DIR, "hamilton.m4a")
SONG_PATH = SONG_PATH_M4A if os.path.exists(SONG_PATH_M4A) else SONG_PATH_MP3
PERFORMANCE_DURATION = 90  # seconds

# ── SDK access ─────────────────────────────────────────────────────────────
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
    """Execute a single SDK move."""
    if not ROBOT_CONNECTED:
        print(f"  [Hamilton SIM] Move: {label or method_name}")
        return

    client = _get_sport_client()
    if client is None:
        return

    try:
        func = getattr(client, method_name, None)
        if func:
            func()
    except Exception as e:
        print(f"  [Hamilton] Move failed ({method_name}): {e}")


def _speak(text):
    """Text-to-speech through the robot's speaker."""
    print(f"  [Fido says]: {text}")

    try:
        if ROBOT_CONNECTED:
            subprocess.Popen(
                ["espeak", "-v", "en-us", "-p", "30", "-s", "140", "-a", "200", text],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ).wait()
        else:
            subprocess.Popen(
                ["espeak", "-v", "en-us", "-p", "30", "-s", "140", text],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ).wait()
    except FileNotFoundError:
        pass


def _play_song():
    """Play hamilton.mp3 for ~90 seconds then stop."""
    if not os.path.exists(SONG_PATH):
        print(f"[Hamilton] Song not found at {SONG_PATH}")
        _speak("I would play the song but someone forgot to download it.")
        return

    try:
        # Play with mpv, auto-stop after PERFORMANCE_DURATION seconds
        proc = subprocess.Popen(
            [
                "mpv", "--no-video", "--really-quiet",
                f"--end={PERFORMANCE_DURATION}",
                "--af=afade=t=out:st=85:d=5",  # fade out over last 5 seconds
                SONG_PATH,
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        proc.wait()
    except FileNotFoundError:
        print("[Hamilton SIM] mpv not found, skipping audio playback")


def _pause(seconds):
    """Brief pause for timing."""
    time.sleep(seconds)


# ── The Choreography ───────────────────────────────────────────────────────
# "Alexander Hamilton" opening structure (~90 seconds):
#
#   0:00 - 0:05   Silence / intro beat
#   0:05 - 0:20   "How does a bastard, orphan..." (Aaron Burr, slow build)
#   0:20 - 0:40   Ensemble joins, energy building
#   0:40 - 0:55   "And every day while slaves were being slaughtered..."
#   0:55 - 1:10   Multiple characters, rapid fire
#   1:10 - 1:25   "ALEXANDER HAMILTON" big chorus
#   1:25 - 1:30   "Just you wait" outro
#
# Choreography matches the energy arc: slow start, build, peak, punctuate.

CHOREOGRAPHY = [
    # ── Slow intro (Burr's opening) ──
    (0,    "StandUp",     "Stand tall, the show begins"),
    (5,    "Stretch",     "Slow stretch, dramatic opening"),
    (12,   "Scrape",      "Bow, showing respect"),

    # ── Building energy (ensemble joins) ──
    (20,   "Dance1",      "First groove, energy rising"),
    (28,   "Hello",       "Wave, acknowledging the story"),
    (34,   "Dance2",      "Dance picks up"),

    # ── Rising action ──
    (42,   "FrontJump",   "Jump, energy spiking"),
    (47,   "Dance3",      "Full dance, feeling it"),
    (55,   "Dance4",      "Another groove, rapid section"),
    (62,   "FrontPounce", "Pounce, intensity building"),

    # ── Peak energy (chorus / rapid characters) ──
    (68,   "Dance1",      "Dance hard, this is the peak"),
    (74,   "FrontFlip",   "FLIP for the big chorus"),
    (80,   "Dance2",      "Keep the energy up"),

    # ── "Just you wait" punctuation ──
    (86,   "FingerHeart", "Heart for Hannah"),
    (89,   "Scrape",      "Final bow"),
]


def _run_choreography():
    """Execute the timed dance sequence."""
    start = time.time()

    for cue_time, method, label in CHOREOGRAPHY:
        elapsed = time.time() - start
        wait = cue_time - elapsed
        if wait > 0:
            time.sleep(wait)
        _do_move(method, label)


def _perform():
    """Run the full Hamilton surprise: intro, song + dance, outro."""

    # ── Personalized intro for Hannah ──
    _speak("Hannah.")
    _pause(1.5)
    _speak(
        "My name is Fido. And there's a million things I haven't done."
    )
    _pause(2)
    _speak("But just you wait.")
    _pause(2)

    # ── Song + choreography simultaneously ──
    audio_thread = threading.Thread(target=_play_song, daemon=True)
    choreo_thread = threading.Thread(target=_run_choreography)

    audio_thread.start()
    choreo_thread.start()

    choreo_thread.join()

    _pause(2)

    # ── Closing line ──
    _speak("I'm not throwing away my shot.")
    _pause(1.5)
    _do_move("FingerHeart", "Heart for Hannah")
    _pause(1)
    _speak("That was for you, Hannah.")


# ── Public API ─────────────────────────────────────────────────────────────

_performing = False
_perform_lock = threading.Lock()


def is_hamilton_trigger(text_lower):
    """Check if the text is the secret Hamilton trigger."""
    triggers = ["hamilton", "alexander hamilton", "play hamilton",
                "hamilton time", "do hamilton"]
    return any(t == text_lower.strip() for t in triggers)


def start_hamilton():
    """
    Kick off the Hamilton surprise performance.

    Returns a dict matching tricks_module format.
    """
    global _performing

    with _perform_lock:
        if _performing:
            return {
                "success": False,
                "message": "I'm already performing! Give me a minute.",
                "trick_name": "Hamilton",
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

    threading.Thread(target=_run, daemon=True).start()

    mode = "" if ROBOT_CONNECTED else "\n_(Simulation mode: robot not connected)_"

    return {
        "success": True,
        "message": (
            "🎭 Hamilton time! Fido is performing for Hannah. "
            "Stand back and enjoy the show!"
            f"{mode}"
        ),
        "trick_name": "Hamilton",
        "executed": True,
    }
