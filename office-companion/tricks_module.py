"""
Tricks module for Office Dog (Fido).
Wraps Unitree Go2 EDU Plus SDK movement commands into simple functions
that can be called from both voice and Slack interfaces.

When the robot is not connected (e.g., running on WSL2 for development),
all commands run in "simulation mode" and just return what the robot
WOULD do without sending actual SDK commands.

When the robot IS connected, these functions send real commands via
the unitree_sdk2_python library over CycloneDDS.
"""

import random
import os

# ── Robot connection state ──────────────────────────────────────────────────
# Set ROBOT_CONNECTED=true in .env when the physical robot is available.
# When false, everything works in simulation/demo mode.
ROBOT_CONNECTED = os.getenv("ROBOT_CONNECTED", "false").lower() == "true"
ROBOT_IP = os.getenv("ROBOT_IP", "192.168.123.15")  # Default Go2 IP over ethernet

# SDK client (initialized lazily when robot is connected)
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

        ChannelFactoryInitialize(0, "enp2s0")  # DDS network interface on Jetson
        _sport_client = SportClient()
        _sport_client.SetTimeout(5.0)
        _sport_client.Init()
        print("[Tricks] SDK sport client initialized successfully.")
        return _sport_client
    except ImportError:
        print("[Tricks] unitree_sdk2py not installed. Running in simulation mode.")
        return None
    except Exception as e:
        print(f"[Tricks] Failed to initialize SDK: {e}. Running in simulation mode.")
        return None


# ── Trick definitions ───────────────────────────────────────────────────────
# Each trick has: name, sdk_method (string), description, emoji, category

TRICKS = {
    # Greeting / Social
    "hello":        {"name": "Wave Hello",      "method": "Hello",        "desc": "Fido lifts a paw and waves hello!", "emoji": "👋", "category": "social"},
    "wave":         {"name": "Wave Hello",      "method": "Hello",        "desc": "Fido lifts a paw and waves hello!", "emoji": "👋", "category": "social"},
    "heart":        {"name": "Finger Heart",    "method": "FingerHeart",  "desc": "Fido makes a heart shape. Adorable.", "emoji": "💕", "category": "social"},
    "bow":          {"name": "Bow",             "method": "Scrape",       "desc": "Fido takes a bow!", "emoji": "🎩", "category": "social"},

    # Dance
    "dance":        {"name": "Random Dance",    "method": "RANDOM_DANCE", "desc": "Fido busts out a dance move!", "emoji": "💃", "category": "dance"},
    "dance1":       {"name": "Dance 1",         "method": "Dance1",       "desc": "Fido performs dance routine #1!", "emoji": "💃", "category": "dance"},
    "dance2":       {"name": "Dance 2",         "method": "Dance2",       "desc": "Fido performs dance routine #2!", "emoji": "💃", "category": "dance"},
    "dance3":       {"name": "Dance 3",         "method": "Dance3",       "desc": "Fido performs dance routine #3!", "emoji": "💃", "category": "dance"},
    "dance4":       {"name": "Dance 4",         "method": "Dance4",       "desc": "Fido performs dance routine #4!", "emoji": "💃", "category": "dance"},
    "dance 1":      {"name": "Dance 1",         "method": "Dance1",       "desc": "Fido performs dance routine #1!", "emoji": "💃", "category": "dance"},
    "dance 2":      {"name": "Dance 2",         "method": "Dance2",       "desc": "Fido performs dance routine #2!", "emoji": "💃", "category": "dance"},
    "dance 3":      {"name": "Dance 3",         "method": "Dance3",       "desc": "Fido performs dance routine #3!", "emoji": "💃", "category": "dance"},
    "dance 4":      {"name": "Dance 4",         "method": "Dance4",       "desc": "Fido performs dance routine #4!", "emoji": "💃", "category": "dance"},

    # Acrobatic
    "flip":         {"name": "Front Flip",      "method": "FrontFlip",    "desc": "Fido does a front flip! Stand back!", "emoji": "🤸", "category": "acrobatic"},
    "frontflip":    {"name": "Front Flip",      "method": "FrontFlip",    "desc": "Fido does a front flip! Stand back!", "emoji": "🤸", "category": "acrobatic"},
    "backflip":     {"name": "Back Flip",       "method": "BackFlip",     "desc": "Fido nails a backflip!", "emoji": "🤸", "category": "acrobatic"},
    "jump":         {"name": "Jump",            "method": "FrontJump",    "desc": "Fido leaps forward!", "emoji": "⬆️", "category": "acrobatic"},
    "pounce":       {"name": "Pounce",          "method": "FrontPounce",  "desc": "Fido pounces like a predator!", "emoji": "🐾", "category": "acrobatic"},
    "handstand":    {"name": "Handstand",       "method": "HandStand",    "desc": "Fido does a handstand! Show-off.", "emoji": "🤩", "category": "acrobatic"},

    # Posture
    "sit":          {"name": "Sit",             "method": "Sit",          "desc": "Fido sits down like a good boy.", "emoji": "🐕", "category": "posture"},
    "stand":        {"name": "Stand Up",        "method": "StandUp",      "desc": "Fido stands back up, ready for action.", "emoji": "🐕‍🦺", "category": "posture"},
    "lie down":     {"name": "Lie Down",        "method": "LieDown",      "desc": "Fido lies down for a rest.", "emoji": "😴", "category": "posture"},
    "lay down":     {"name": "Lie Down",        "method": "LieDown",      "desc": "Fido lies down for a rest.", "emoji": "😴", "category": "posture"},
    "stretch":      {"name": "Stretch",         "method": "Stretch",      "desc": "Fido does a big stretch. Good morning!", "emoji": "🌅", "category": "posture"},
    "roll":         {"name": "Roll Over",       "method": "Wallow",       "desc": "Fido rolls around on the ground!", "emoji": "🔄", "category": "posture"},
    "roll over":    {"name": "Roll Over",       "method": "Wallow",       "desc": "Fido rolls around on the ground!", "emoji": "🔄", "category": "posture"},
}

# Tricks suitable for random selection (one entry per unique trick, skip aliases)
RANDOM_POOL = [
    "hello", "heart", "bow", "dance", "flip", "backflip", "jump",
    "pounce", "sit", "stretch", "roll",
]

# Impressive tricks for "show off" sequences
SHOW_OFF_SEQUENCE = ["hello", "dance", "flip", "bow"]


def _execute_sdk_command(method_name):
    """Send an actual SDK command to the robot."""
    client = _get_sport_client()
    if client is None:
        return False

    try:
        if method_name == "RANDOM_DANCE":
            method_name = random.choice(["Dance1", "Dance2", "Dance3", "Dance4"])

        func = getattr(client, method_name, None)
        if func:
            func()
            return True
        else:
            print(f"[Tricks] SDK method '{method_name}' not found on sport client.")
            return False
    except Exception as e:
        print(f"[Tricks] SDK command failed: {e}")
        return False


# ── Public API (called by bot.py and voice pipeline) ────────────────────────

def do_trick(trick_name):
    """
    Execute a trick by name. Works for both voice and Slack.

    Returns a dict with:
      - success (bool): whether the trick was found
      - message (str): what to say/post in response
      - trick_name (str): the canonical trick name
      - executed (bool): whether the SDK command was actually sent
    """
    trick_key = trick_name.lower().strip()

    if trick_key not in TRICKS:
        return {
            "success": False,
            "message": f"I don't know that trick. Try `/dog tricks` to see what I can do!",
            "trick_name": None,
            "executed": False,
        }

    trick = TRICKS[trick_key]
    method = trick["method"]

    # Handle random dance
    if method == "RANDOM_DANCE":
        actual_method = random.choice(["Dance1", "Dance2", "Dance3", "Dance4"])
    else:
        actual_method = method

    # Try to execute on the actual robot
    executed = _execute_sdk_command(actual_method)

    if ROBOT_CONNECTED and executed:
        message = f"{trick['emoji']} {trick['desc']}"
    elif ROBOT_CONNECTED and not executed:
        message = f"Tried to do {trick['name']} but something went wrong. I might need a reboot."
    else:
        # Simulation mode: report what would happen
        message = f"{trick['emoji']} {trick['desc']}"
        if os.getenv("SHOW_SIM_MODE", "false").lower() == "true":
            message += "\n_(Simulation mode: robot not connected)_"

    return {
        "success": True,
        "message": message,
        "trick_name": trick["name"],
        "executed": executed,
    }


def random_trick():
    """Pick and execute a random trick. Great for 'do a trick' voice commands."""
    trick_key = random.choice(RANDOM_POOL)
    return do_trick(trick_key)


def show_off():
    """
    Execute a sequence of impressive tricks with brief pauses.
    Returns a combined message for all tricks performed.
    """
    messages = []
    for trick_key in SHOW_OFF_SEQUENCE:
        result = do_trick(trick_key)
        if result["success"]:
            messages.append(result["message"])

    if messages:
        return {
            "success": True,
            "message": "Watch this!\n\n" + "\n".join(messages),
            "trick_name": "Show Off Sequence",
            "executed": ROBOT_CONNECTED,
        }
    return {
        "success": False,
        "message": "Hmm, I got stage fright. Try again?",
        "trick_name": None,
        "executed": False,
    }


def list_tricks():
    """Return a formatted list of all available tricks, grouped by category."""
    categories = {
        "social": {"label": "Greeting and Social", "emoji": "👋", "tricks": []},
        "dance": {"label": "Dance Routines", "emoji": "💃", "tricks": []},
        "acrobatic": {"label": "Acrobatic Tricks", "emoji": "🤸", "tricks": []},
        "posture": {"label": "Posture and Relaxation", "emoji": "🐕", "tricks": []},
    }

    # Deduplicate: only show one entry per unique trick name
    seen = set()
    for key, trick in TRICKS.items():
        if trick["name"] not in seen:
            seen.add(trick["name"])
            cat = trick["category"]
            if cat in categories:
                categories[cat]["tricks"].append(f"  {trick['emoji']} *{trick['name']}* - `{key}`")

    lines = ["Here's everything I can do:\n"]
    for cat_info in categories.values():
        if cat_info["tricks"]:
            lines.append(f"*{cat_info['emoji']} {cat_info['label']}:*")
            lines.extend(cat_info["tricks"])
            lines.append("")

    lines.append("Try `/dog trick [name]` or just say \"Fido, do a [trick]\"!")
    return "\n".join(lines)


def is_trick_request(text_lower):
    """
    Check if the text looks like someone asking for a trick.
    Used by smart_route() to detect voice commands.
    """
    trick_phrases = [
        "do a trick", "show me a trick", "do a flip", "do a backflip",
        "do a dance", "dance for me", "show me a dance",
        "wave", "say hello", "shake", "paw",
        "sit down", "sit", "stand up", "lie down", "lay down",
        "stretch", "roll over", "jump", "pounce", "handstand",
        "show off", "do something cool", "do something",
        "trick", "flip", "backflip", "dance",
    ]
    return any(phrase in text_lower for phrase in trick_phrases)


def parse_trick_from_voice(text_lower):
    """
    Parse a voice command and figure out which trick they're asking for.
    Returns a trick key or None.

    Examples:
      "do a flip" -> "flip"
      "show me a dance" -> "dance"
      "say hello" -> "hello"
      "do a trick" -> None (caller should use random_trick)
      "sit down" -> "sit"
      "roll over" -> "roll over"
    """
    # Check for "show off" / "do something cool" first
    if any(p in text_lower for p in ["show off", "do something cool", "impress me"]):
        return "SHOW_OFF"

    # Check for random trick requests
    if any(p in text_lower for p in ["do a trick", "show me a trick", "do something"]):
        return "RANDOM"

    # Try to find a specific trick
    # Check longer phrases first to avoid partial matches
    ordered_keys = sorted(TRICKS.keys(), key=len, reverse=True)
    for key in ordered_keys:
        if key in text_lower:
            return key

    # Check common voice variations
    voice_map = {
        "say hello": "hello",
        "shake": "hello",
        "paw": "hello",
        "shake a paw": "hello",
        "give me a paw": "hello",
        "dance for me": "dance",
        "show me a dance": "dance",
        "do a dance": "dance",
        "sit down": "sit",
        "get up": "stand",
        "wake up": "stand",
    }
    for phrase, trick_key in voice_map.items():
        if phrase in text_lower:
            return trick_key

    return None
