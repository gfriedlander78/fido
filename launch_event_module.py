"""
Launch Event Module -- Fido's scripted company debut.

A fully scripted comedy routine between Greg and Fido for the
AAE Intelligence launch event. Each "beat" is triggered by Greg
via a discreet Slack command on his phone (/dog 1 through /dog 9).
The crowd sees natural banter; they don't see the triggers.

After beat 9, Greg says "Showtime" which triggers the full
choreographed song + dance (handled by showtime_module).

HIDDEN: Not listed in /dog help or /dog tricks. Secret commands only.

TTS: Fido speaks all his lines out loud through the robot's speaker.
On the Jetson, uses espeak or piper for TTS. In dev/sim mode, prints
the lines and optionally uses local TTS.
"""

import os
import time
import threading
import subprocess

# ── Config ─────────────────────────────────────────────────────────────────
ROBOT_CONNECTED = os.getenv("ROBOT_CONNECTED", "false").lower() == "true"
DRUMROLL_PATH = os.path.join(os.path.dirname(__file__), "drumroll.mp3")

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
        print(f"  [Launch SIM] Move: {label or method_name}")
        return

    client = _get_sport_client()
    if client is None:
        return

    try:
        func = getattr(client, method_name, None)
        if func:
            func()
    except Exception as e:
        print(f"  [Launch] Move failed ({method_name}): {e}")


def _speak(text):
    """
    Text-to-speech: Fido says the line out loud.

    On the Jetson (robot connected): uses espeak or piper.
    In dev mode: prints the line, tries local TTS if available.
    """
    print(f"  [Fido says]: {text}")

    if ROBOT_CONNECTED:
        try:
            # Primary: espeak (pre-installed on most Ubuntu/Jetson)
            # Using a slightly lower pitch and slower rate for a
            # robot-dog personality voice
            subprocess.Popen(
                [
                    "espeak",
                    "-v", "en-us",
                    "-p", "30",       # lower pitch
                    "-s", "140",      # speaking rate
                    "-a", "200",      # amplitude (volume)
                    text,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).wait()
        except FileNotFoundError:
            try:
                # Fallback: piper or festival
                subprocess.Popen(
                    ["festival", "--tts"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                ).communicate(input=text.encode())
            except FileNotFoundError:
                print("  [Launch] No TTS engine found on robot.")
    else:
        # Dev mode: try espeak locally, otherwise just print
        try:
            subprocess.Popen(
                ["espeak", "-v", "en-us", "-p", "30", "-s", "140", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).wait()
        except FileNotFoundError:
            pass  # Just the print above is fine for dev


def _play_audio(path):
    """Play an audio file (for drumroll, etc.)."""
    if not os.path.exists(path):
        print(f"  [Launch] Audio file not found: {path}")
        return

    try:
        subprocess.Popen(
            ["mpv", "--no-video", "--really-quiet", path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        print(f"  [Launch SIM] Would play: {path}")


def _pause(seconds):
    """Brief pause for comedic timing."""
    time.sleep(seconds)


# ── The Script ─────────────────────────────────────────────────────────────
# Each beat is a function that runs Fido's side of the exchange.
# Greg says his lines live in front of the crowd.
# Greg triggers each beat from his phone via /dog 1, /dog 2, etc.


def beat_1():
    """
    THE ENTRANCE / CHINA JOKE

    Greg triggers this when Fido arrives in the room (via follow mode
    or someone walking him in).

    Greg's cue: (Fido walks in, crowd reacts)
    Fido speaks, then Greg responds live.
    """
    _do_move("StandUp", "Stand tall, making an entrance")
    _pause(1)
    _speak("Hey Greg! Thanks for smuggling me out of China.")
    _pause(2.5)
    _speak("I know the Orange Man really screwed you with the tariffs!")
    _pause(1)
    # Evil laugh: Fido does a little shimmy/dance as the "laugh"
    _do_move("Dance1", "Evil laugh shimmy")

    # Greg responds live: "Let's keep politics out of this.
    #                      Don't make me regret this!"

    return (
        "Beat 1: The Entrance. "
        "Fido delivered the China/tariffs joke with evil laugh."
    )


def beat_2():
    """
    AI TAKEOVER

    Greg's cue: (after Greg says "Don't make me regret this!")
    """
    _speak(
        "You realize artificial intelligence is advancing so fast "
        "that I'm going to take over your company."
    )

    # Greg responds live: "You are very confident for a pile of metal."
    # (Greg triggers beat 3 after he says his line, or we auto-reply)
    # For tighter timing, Fido's comeback is part of this same beat
    # with a pause for Greg's line.
    _pause(5)  # wait for Greg to deliver "pile of metal" line + laughs

    _speak("That's what they say.")
    _do_move("Sit", "Confident sit")

    return "Beat 2: AI takeover exchange complete."


def beat_3():
    """
    HELLO EVERYONE / CROWD SCAN

    Greg's cue: "OK, can we focus on why we're here today?"
    Fido: "Yes, you want me to perform like a monkey. I mean, a dog."
    Greg: "That was the original idea, but I'm starting to doubt it.
           First, let me have you say hello to everyone."
    """
    _speak("Yes. You want me to perform like a monkey.")
    _pause(1.5)
    _speak("I mean, a dog.")

    # Greg responds live: "That was the original idea, but I'm starting
    # to doubt it. First, let me have you say hello to everyone."

    return "Beat 3: Monkey/dog joke delivered. Waiting for Greg's hello cue."


def beat_4():
    """
    GREETING THE CROWD

    Greg's cue: (after Greg says "say hello to everyone")
    Fido scans the crowd, waves, greets people.
    """
    _do_move("StandUp", "Stand up tall")
    _pause(1)

    # Scan left to right (head movement via body sway)
    _speak("Hello everyone!")
    _pause(1)

    # Wave to the crowd
    _do_move("Hello", "Wave hello")
    _pause(2)

    _speak("Nice to see you.")
    _pause(1.5)
    _speak("Nice to see you too.")
    _pause(1)

    # Handshakes / high fives
    _do_move("Hello", "Handshake gesture")
    _pause(2)
    _do_move("Hello", "Another handshake")
    _pause(1.5)

    _speak("High five!")
    _do_move("Hello", "High five gesture")

    return "Beat 4: Crowd greeting complete."


def beat_5():
    """
    WHERE'S MARGO?

    Fido looks around, calls out Margo, thanks her for approving
    the purchase. Does stretching moves.
    """
    _pause(1)
    _speak("Where's Margo?")
    _pause(3)  # let the crowd react, Margo reacts

    _speak(
        "Thanks for not vetoing my purchase! "
        "It was pretty cramped in the box!"
    )
    _pause(2)

    # Stretching moves -- just got out of the box
    _do_move("Stretch", "Big stretch, out of the box")
    _pause(3)
    _do_move("Stretch", "Another stretch")

    # Greg responds live: "Don't talk to her. Can you focus please?"

    return "Beat 5: Margo callout and stretches done."


def beat_6():
    """
    YES BOSS MAN / SALUTE

    Greg's cue: "Don't talk to her. Can you focus please?"
    """
    _speak("Yes, Boss Man.")
    _pause(0.5)

    # Salute: wave/hello gesture works as a salute stand-in
    _do_move("Hello", "Salute")

    # Greg responds live: "Do you remember why we are here?"

    return "Beat 6: Boss Man salute."


def beat_7():
    """
    AAE INTELLIGENCE BRANDING

    Greg's cue: "Do you remember why we are here?"
    """
    _speak(
        'Yeah. You want to be more like me, '
        'so you are "branding" yourself as AAE Intelligence.'
    )

    # Greg responds live: "That's correct."

    return "Beat 7: Branding line delivered."


def beat_8():
    """
    NVIDIA BRAIN / SMARTER THAN YOU

    Greg's cue: (after Greg says "That's correct.")
    Fido sets up the two-line exchange.
    """
    _speak("You know what, Boss Man?")

    # Greg responds live: "What?"
    _pause(4)  # wait for Greg to say "What?"

    _speak("Still doesn't make you smarter than me!")
    _pause(1.5)
    _speak("My brain is an NVIDIA chip.")
    _do_move("Dance1", "Smug little dance")

    # Greg responds live: "Let's just do what you've been practicing."

    return "Beat 8: NVIDIA brain burn delivered."


def beat_9():
    """
    THE INTRODUCTION / DRUMROLL

    Greg's cue: "Let's just do what you've been practicing."
    Fido makes the grand introduction, asks for drumroll, plays it.
    Then Greg says "Showtime" to trigger the performance.
    """
    _do_move("StandUp", "Stand tall for the announcement")
    _pause(1)

    _speak(
        "Ladies and Gentlemen! "
        "I would like to introduce, for the first time, "
        "the debut of the AAE Intelligence rap!"
    )
    _pause(2)
    _speak("Performed by yours truly!")
    _pause(2.5)

    _speak("Can someone give me a drum roll?")
    _pause(3)  # let the crowd react

    # Play the drumroll sound
    _play_audio(DRUMROLL_PATH)

    # Greg says "Showtime" after the drumroll -- triggers showtime_module

    return "Beat 9: Grand intro and drumroll. Ready for SHOWTIME."


# ── Beat registry ──────────────────────────────────────────────────────────

BEATS = {
    "1": beat_1,
    "2": beat_2,
    "3": beat_3,
    "4": beat_4,
    "5": beat_5,
    "6": beat_6,
    "7": beat_7,
    "8": beat_8,
    "9": beat_9,
}


# ── Public API ─────────────────────────────────────────────────────────────

def is_launch_command(text):
    """Check if the text is a launch event beat trigger."""
    stripped = text.strip()
    return stripped in BEATS


def is_authorized(user_id):
    """Check if a Slack user is authorized to trigger launch beats."""
    import config
    if not config.LAUNCH_EVENT_USERS:
        # If no users configured, allow anyone (for dev/testing)
        return True
    return user_id in config.LAUNCH_EVENT_USERS


def run_beat(beat_number, user_id=None):
    """
    Execute a specific beat of the launch script.

    Runs in a background thread so Slack isn't blocked
    (TTS and moves take real time).

    Args:
        beat_number: which beat to run (1-9)
        user_id: Slack user ID of the person triggering it

    Returns a Slack response dict (only visible to the triggering user, ephemeral).
    """
    # Check authorization
    if user_id and not is_authorized(user_id):
        return {
            "success": False,
            "message": "Nice try. This one's above your pay grade.",
        }

    beat_key = str(beat_number).strip()

    if beat_key not in BEATS:
        return {
            "success": False,
            "message": f"No beat {beat_key}. Valid beats: 1-9.",
        }

    beat_func = BEATS[beat_key]

    def _run():
        try:
            result_msg = beat_func()
            print(f"  [Launch] {result_msg}")
        except Exception as e:
            print(f"  [Launch] Beat {beat_key} error: {e}")

    # Run in background so Slack responds immediately
    threading.Thread(target=_run, daemon=True).start()

    # Return a quiet confirmation to the triggering user only
    return {
        "success": True,
        "message": f"Beat {beat_key} running.",
    }
