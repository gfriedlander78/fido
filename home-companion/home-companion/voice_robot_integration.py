"""
Voice Bot Integration with Unitree Go2 Robot Dog

This module shows how to integrate voice commands with actual robot actions.
It extends the voice command router to trigger physical movements and actions
on the Unitree Go2 EDU Plus.

Example robot commands:
    - "Fido, sit!" -> Robot performs sit action
    - "Fido, stand up!" -> Robot stands
    - "Fido, do a backflip!" -> Robot performs backflip
    - "Fido, wag your tail" -> Tail movement (if equipped)

This is an EXAMPLE module. Uncomment and customize based on your setup.

Requirements:
    - Unitree SDK installed: unitree_sdk2py
    - Robot connected via Ethernet (typically enp2s0 on Jetson)
    - Voice modules (voice_config, voice_module, voice_commands)

WARNING: These are example implementations. Test carefully before running
on your actual robot. Always have manual emergency stop ready.
"""

import os
import threading
import time
from typing import Optional
from dotenv import load_dotenv

# Import voice modules
from voice_config import DOG_NAME, OPENAI_API_KEY
from voice_commands import route_command

load_dotenv()

# Robot connection settings
ROBOT_CONNECTED = os.getenv("ROBOT_CONNECTED", "false").lower() == "true"
ROBOT_INTERFACE = os.getenv("ROBOT_INTERFACE", "enp2s0")  # Ethernet interface on Jetson

# Global robot client
_sport_client = None
_motion_client = None


# ────────────────────────────────────────────────────────────────────────────────
# Robot SDK Initialization
# ────────────────────────────────────────────────────────────────────────────────

def _get_sport_client():
    """
    Initialize Unitree Sport Client for dog motion control.

    The Sport Client handles basic movement commands like:
    - Sit, stand, lie down
    - Walk, trot, run
    - Backflip, front flip
    - Custom gait control

    Returns:
        SportClient or None if not connected
    """
    global _sport_client

    if _sport_client is not None:
        return _sport_client

    if not ROBOT_CONNECTED:
        print("ℹ Robot not connected (ROBOT_CONNECTED=false)")
        return None

    try:
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.go2.sport.sport_client import SportClient

        print(f"🤖 Initializing Sport Client on {ROBOT_INTERFACE}...")

        ChannelFactoryInitialize(0, ROBOT_INTERFACE)
        _sport_client = SportClient()
        _sport_client.SetTimeout(5.0)

        print("✓ Sport Client initialized")
        return _sport_client

    except Exception as e:
        print(f"❌ Failed to initialize Sport Client: {e}")
        return None


# ────────────────────────────────────────────────────────────────────────────────
# Robot Action Handlers (Example Implementations)
# ────────────────────────────────────────────────────────────────────────────────

def robot_sit():
    """
    Command: Fido, sit!
    Makes the robot dog sit down.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to sit...")
        # API: RobotControl(api_id, param)
        # api_id=5, param=0 = Sit command
        client.RobotControl(api_id=5, param=0)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_stand():
    """
    Command: Fido, stand up! / Fido, stand!
    Makes the robot dog stand on all four legs.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to stand...")
        # api_id=6, param=0 = Stand command
        client.RobotControl(api_id=6, param=0)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_lie_down():
    """
    Command: Fido, lie down! / Fido, rest!
    Makes the robot dog lie down.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to lie down...")
        # api_id=7, param=0 = Lie down command
        client.RobotControl(api_id=7, param=0)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_walk():
    """
    Command: Fido, walk! / Fido, let's walk!
    Makes the robot dog walk forward.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to walk...")
        # api_id=0, param=0 = Walk command
        client.RobotControl(api_id=0, param=0)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_trot():
    """
    Command: Fido, trot! / Fido, go fast!
    Makes the robot dog trot (faster walk).
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to trot...")
        # api_id=1, param=0 = Trot command
        client.RobotControl(api_id=1, param=0)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_backflip():
    """
    Command: Fido, do a backflip! / Fido, backflip!
    Makes the robot dog perform a backflip.

    WARNING: This is an acrobatic move. Make sure there's space and
    the robot is on a safe surface before executing.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to backflip (WARNING: acrobatic move)...")
        # api_id=3, param=0 = Backflip command
        client.RobotControl(api_id=3, param=0)
        time.sleep(2.0)  # Give it time to complete
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_dance():
    """
    Command: Fido, dance! / Fido, do a dance!
    Makes the robot dog perform a dance routine.

    This typically involves a sequence of movements programmed
    into the robot's motion library.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("🐕 Commanding robot to dance...")
        # Example: sequence of movements
        # This would need to be customized based on your robot's API
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


def robot_stop():
    """
    Stop any current robot motion immediately.
    """
    client = _get_sport_client()
    if not client:
        return False

    try:
        print("⛔ Stopping robot motion...")
        # api_id=10, param=0 = Stop command
        client.RobotControl(api_id=10, param=0)
        return True
    except Exception as e:
        print(f"⚠ Error: {e}")
        return False


# ────────────────────────────────────────────────────────────────────────────────
# Voice Command Router Integration
# ────────────────────────────────────────────────────────────────────────────────

def voice_command_with_robot_actions(user_input: str) -> str:
    """
    Extended command router that handles both voice responses AND robot actions.

    This function:
    1. Checks for robot commands (sit, stand, walk, etc.)
    2. Executes the robot action if found
    3. Routes to standard voice command handler for response
    4. Combines robot action with verbal response

    Example:
        Input: "Fido, sit!"
        Action: Robot sits
        Response: "Okay! I'm sitting now!"

    Args:
        user_input: Raw user command text

    Returns:
        Response text (from voice_commands.route_command)
    """
    user_lower = user_input.lower()

    # Check for robot commands and execute
    if any(word in user_lower for word in ["sit", "sitting"]):
        robot_sit()

    elif any(word in user_lower for word in ["stand", "standing", "stand up", "get up"]):
        robot_stand()

    elif any(word in user_lower for word in ["lie down", "rest", "lay down"]):
        robot_lie_down()

    elif any(word in user_lower for word in ["walk", "walking"]):
        robot_walk()

    elif any(word in user_lower for word in ["trot", "trotting", "go fast"]):
        robot_trot()

    elif any(word in user_lower for word in ["backflip", "flip", "backwards flip"]):
        robot_backflip()

    elif any(word in user_lower for word in ["dance", "dancing", "dance routine"]):
        robot_dance()

    elif any(word in user_lower for word in ["stop", "freeze", "hold"]):
        robot_stop()

    # Always generate a voice response
    # The standard route_command will handle the voice part
    return route_command(user_input, DOG_NAME)


# ────────────────────────────────────────────────────────────────────────────────
# Usage Example
# ────────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n=== {DOG_NAME} Voice-Robot Integration Example ===\n")

    if ROBOT_CONNECTED:
        print("✓ Robot connection enabled (ROBOT_CONNECTED=true)")
    else:
        print("ℹ Robot connection disabled (ROBOT_CONNECTED=false)")
        print("  Set ROBOT_CONNECTED=true in .env to enable robot control\n")

    # Example test commands
    test_commands = [
        f"{DOG_NAME}, sit!",
        f"{DOG_NAME}, stand up!",
        f"{DOG_NAME}, walk!",
        f"{DOG_NAME}, do a backflip!",
        f"{DOG_NAME}, dance!",
        f"{DOG_NAME}, lie down",
    ]

    print("Example commands:\n")
    for cmd in test_commands:
        print(f"  → {cmd}")
    print()

    # Optionally test one command
    if len(sys.argv) > 1:
        test_cmd = " ".join(sys.argv[1:])
        print(f"Testing: \"{test_cmd}\"")
        response = voice_command_with_robot_actions(test_cmd)
        print(f"Response: {response}")

# ────────────────────────────────────────────────────────────────────────────────
# Integration with voice_bot.py
# ────────────────────────────────────────────────────────────────────────────────
#
# To use this with voice_bot.py, modify voice_bot.py step 4:
#
# Instead of:
#     response_text = route_command(transcription, DOG_NAME)
#
# Use:
#     from voice_robot_integration import voice_command_with_robot_actions
#     response_text = voice_command_with_robot_actions(transcription)
#
# This will execute robot actions AND generate voice responses together.
#
