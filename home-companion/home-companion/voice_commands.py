"""
Voice Command Router for Fido Home Companion

This module maps spoken commands to specific actions and responses.
It handles both built-in commands and falls back to GPT-4 for general questions.

Command Categories:
1. Greetings: "hello", "hi", "hey"
2. Tricks: "sit", "shake", "dance", "backflip", etc.
3. Information: "time", "weather", "joke", "tell me a joke"
4. General: Anything else (uses GPT-4)

The command router extracts the command from transcribed text,
checks for built-in handlers first, then falls back to GPT-4 if needed.
"""

import asyncio
import logging
import random
import re
from datetime import datetime
from typing import Optional, Dict, Callable, Tuple

from openai import OpenAI
from voice_config import (
    OPENAI_API_KEY,
    DOG_NAME,
    DOG_PERSONALITY,
    DOG_MAX_RESPONSE_LENGTH,
    ENABLE_PERSONALITY_RESPONSE,
)

logger = logging.getLogger(__name__)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Sport commands from Go2 (spoken phrase -> SPORT_CMD ID)
# Full list from unitree_webrtc_connect.constants.SPORT_CMD
# Each entry maps a natural spoken phrase to the Go2's sport API ID
SPORT_COMMANDS = {
    # ── Basics ──
    "sit": 1009,
    "sit down": 1009,
    "stand": 1004,
    "stand up": 1004,
    "get up": 1004,
    "lie down": 1005,
    "lay down": 1005,
    "rest": 1005,
    "stop": 1003,
    "stay": 1003,
    "balance": 1002,
    "recover": 1006,
    "get up from fall": 1006,

    # ── Greetings / Gestures ──
    "wave": 1016,
    "say hello": 1016,
    "hello": 1016,
    "hi": 1016,
    "heart": 1036,
    "finger heart": 1036,
    "love": 1036,

    # ── Tricks ──
    "stretch": 1017,
    "shake": 1033,
    "wiggle": 1033,
    "shake your butt": 1033,
    "wallow": 1021,
    "roll over": 1021,
    "scrape": 1029,
    "bow": 1029,
    "pounce": 1032,
    "jump": 1031,

    # ── Flips (use with caution!) ──
    "front flip": 1030,
    "frontflip": 1030,
    "flip": 1030,
    "back flip": 1044,
    "backflip": 1044,
    "left flip": 1042,
    "right flip": 1043,

    # ── Dance ──
    "dance": 1022,
    "dance1": 1022,
    "dance 1": 1022,
    "dance2": 1023,
    "dance 2": 1023,

    # ── Advanced / Fun ──
    "moonwalk": 1305,
    "moon walk": 1305,
    "handstand": 1301,
    "hand stand": 1301,
    "bound": 1304,
    "cross step": 1302,
}

# Greeting responses
GREETING_RESPONSES = [
    f"Hi! I'm {DOG_NAME}, excited to see you!",
    f"Hey there! {DOG_NAME} at your service!",
    f"Hello! So happy to meet you! I'm {DOG_NAME}!",
    f"Hi friend! It's me, {DOG_NAME}!",
]

# Joke collection
JOKES = [
    "Why do dogs run in circles? Because it's hard to run in squares!",
    "What do you call a dog magician? A Labracadabrador!",
    "Did you hear about the dog that went to school? He got straight As!",
    "Why do dogs race around before they sit? They're just trying to make a good impression!",
    "What's a dog's favorite type of pizza? Pupperoni!",
    "Why are dogs terrible dancers? Because they have two left feet!",
]

# Fun spoken responses for each trick (keyed by sport command ID)
TRICK_RESPONSES = {
    1009: "Sitting! I'm a good boy!",
    1004: "Standing tall!",
    1005: "Lying down for a rest.",
    1003: "Stopping! I'll stay right here.",
    1002: "Balancing like a pro!",
    1006: "Getting back up!",
    1016: "Hello there!",
    1036: "Sending you love!",
    1017: "Big stretch! That feels good!",
    1033: "Wiggle wiggle wiggle!",
    1021: "Rolling around!",
    1029: "Take a bow!",
    1032: "Pounce!",
    1031: "Jumping!",
    1030: "Front flip! Stand back!",
    1044: "Backflip! Watch out!",
    1042: "Left flip! Here I go!",
    1043: "Right flip! Whee!",
    1022: "Let's dance!",
    1023: "Dance number two!",
    1305: "Moonwalking like Michael Jackson!",
    1301: "Handstand! Look at me!",
    1304: "Boing boing boing!",
    1302: "Fancy footwork!",
}


class CommandRouter:
    """
    Routes voice commands to appropriate handlers.

    Processes transcribed text and returns appropriate responses,
    including sport command IDs for physical tricks.
    """

    def __init__(self, robot_connection=None):
        """
        Initialize the command router.

        Args:
            robot_connection: Optional UnitreeWebRTCConnection for executing sport commands
        """
        self.robot_connection = robot_connection
        self.sport_cmd_handler = None

    def set_sport_command_handler(self, handler: Callable[[int], None]):
        """
        Set a callback for executing sport commands.

        Args:
            handler: Async function that takes a sport command ID
        """
        self.sport_cmd_handler = handler

    def _extract_command(self, text: str) -> Tuple[str, str]:
        """
        Extract the command from transcribed text.

        Removes common filler words and returns the core command.

        Args:
            text: Transcribed text from Whisper API

        Returns:
            Tuple of (command_type, original_text)
        """
        # Convert to lowercase
        text_lower = text.lower().strip()

        # Remove common filler words
        filler_words = ["hey fido", "fido", "can you", "could you", "will you", "please"]
        for word in filler_words:
            text_lower = text_lower.replace(word, "").strip()

        return text_lower, text

    def _handle_greeting(self) -> str:
        """Handle greeting commands."""
        return random.choice(GREETING_RESPONSES)

    def _handle_joke(self) -> str:
        """Handle joke requests."""
        return random.choice(JOKES)

    def _handle_time(self) -> str:
        """Handle time requests."""
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        return f"The time is {time_str}."

    def _handle_trick(self, command_text: str) -> Tuple[str, Optional[int]]:
        """
        Handle trick requests.

        Returns tuple of (response_text, sport_command_id)
        """
        command_lower = command_text.lower().strip()

        # Check for matching sport commands (longest match first to avoid
        # partial matches like "stand" matching before "stand up")
        sorted_commands = sorted(SPORT_COMMANDS.keys(), key=len, reverse=True)
        for sport_name in sorted_commands:
            if sport_name in command_lower:
                sport_id = SPORT_COMMANDS[sport_name]
                response = TRICK_RESPONSES.get(sport_id, f"Watch this!")
                return response, sport_id

        # No matching trick
        return None, None

    async def _handle_general_question(self, question: str) -> str:
        """
        Use GPT-4 to answer general questions.

        This provides a fallback for commands that don't match built-in handlers.

        Args:
            question: The user's question

        Returns:
            Response text
        """
        try:
            if not ENABLE_PERSONALITY_RESPONSE:
                return "I'm not sure about that. Try asking me to do a trick instead!"

            # Build a system prompt with Fido's personality
            system_prompt = (
                f"You are {DOG_NAME}, a {DOG_PERSONALITY}. "
                f"Keep responses short and enthusiastic (under {DOG_MAX_RESPONSE_LENGTH} characters). "
                f"Stay in character as a friendly dog. Be concise and fun."
            )

            # Call GPT-4 API
            response = openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
                temperature=0.7,
                max_tokens=50,  # Keep responses short
            )

            answer = response.choices[0].message.content.strip()

            # Truncate if too long
            if len(answer) > DOG_MAX_RESPONSE_LENGTH:
                answer = answer[:DOG_MAX_RESPONSE_LENGTH].rsplit(' ', 1)[0] + "..."

            return answer

        except Exception as e:
            logger.error(f"GPT-4 API error: {e}")
            return "I got a little confused there. Can you try again?"

    async def route_command(self, transcribed_text: str) -> Tuple[str, Optional[int]]:
        """
        Route a transcribed command to the appropriate handler.

        Process:
        1. Extract the command from the text
        2. Check for greeting
        3. Check for joke request
        4. Check for time request
        5. Check for trick/sport command
        6. Fall back to GPT-4 for general questions

        Args:
            transcribed_text: Text from Whisper API

        Returns:
            Tuple of (response_text, optional_sport_command_id)
        """
        command_text, original_text = self._extract_command(transcribed_text)

        logger.info(f"Routing command: '{command_text}'")

        # Check for greetings
        greeting_keywords = ["hello", "hi", "hey", "greetings", "howdy"]
        if any(keyword in command_text for keyword in greeting_keywords):
            logger.info("Detected greeting")
            return self._handle_greeting(), None

        # Check for joke request
        joke_keywords = ["joke", "funny", "make me laugh", "tell me a joke"]
        if any(keyword in command_text for keyword in joke_keywords):
            logger.info("Detected joke request")
            return self._handle_joke(), None

        # Check for time request
        time_keywords = ["time", "what time", "what's the time"]
        if any(keyword in command_text for keyword in time_keywords):
            logger.info("Detected time request")
            return self._handle_time(), None

        # Check for trick/sport commands
        response, sport_id = self._handle_trick(command_text)
        if sport_id is not None:
            logger.info(f"Detected trick: {sport_id}")
            return response, sport_id

        # Fall back to GPT-4 for general questions
        logger.info("No built-in command matched, using GPT-4")
        response = await self._handle_general_question(original_text)
        return response, None


# Global router instance
_router = None


def init_router(robot_connection=None) -> CommandRouter:
    """Initialize the global command router."""
    global _router
    _router = CommandRouter(robot_connection)
    return _router


def get_router() -> CommandRouter:
    """Get the global command router."""
    global _router
    if _router is None:
        _router = CommandRouter()
    return _router


async def process_voice_command(
    transcribed_text: str,
    sport_command_callback: Optional[Callable[[int], None]] = None
) -> Tuple[str, Optional[int]]:
    """
    Process a transcribed voice command.

    This is the main entry point for handling commands.

    Args:
        transcribed_text: Text from Whisper API
        sport_command_callback: Optional callback for executing sport commands

    Returns:
        Tuple of (response_text, optional_sport_command_id)
    """
    router = get_router()

    if sport_command_callback:
        router.set_sport_command_handler(sport_command_callback)

    response, sport_id = await router.route_command(transcribed_text)
    return response, sport_id


if __name__ == "__main__":
    # Test the router
    import sys

    async def test_commands():
        router = CommandRouter()

        test_cases = [
            "hello",
            "fido tell me a joke",
            "what time is it",
            "can you sit",
            "do a backflip",
            "hello how are you",
            "tell me something interesting",
        ]

        for test in test_cases:
            print(f"\nInput: '{test}'")
            response, sport_id = await router.route_command(test)
            print(f"Response: '{response}'")
            if sport_id:
                print(f"Sport Command ID: {sport_id}")

    asyncio.run(test_commands())
