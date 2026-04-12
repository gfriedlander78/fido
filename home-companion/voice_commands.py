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
from geography_buddy import GeographyBuddy

logger = logging.getLogger(__name__)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# ── Choreographed performance triggers ──
# Maps voice phrases to routine keys in choreography.ROUTINES
PERFORMANCE_TRIGGERS = {
    "play ymca": "ymca",
    "ymca": "ymca",
    "village people": "ymca",
    "do ymca": "ymca",
    "dance ymca": "ymca",
    "yakko": "yakkos_world",
    "yakkos world": "yakkos_world",
    "yakko's world": "yakkos_world",
    "play yakkos world": "yakkos_world",
    "play yakko's world": "yakkos_world",
    "animaniacs": "yakkos_world",
    "countries song": "yakkos_world",
    "nations of the world": "yakkos_world",
}

# ── Geography Buddy triggers ──
GEOGRAPHY_TELL_PREFIXES = [
    "tell me about ",
    "what about ",
    "facts about ",
    "tell ari about ",
    "what do you know about ",
    "country ",
]

GEOGRAPHY_QUIZ_TRIGGERS = [
    "quiz me", "quiz", "geography quiz", "flag quiz",
    "country quiz", "test me", "quiz ari",
]

GEOGRAPHY_RANDOM_TRIGGERS = [
    "random country", "surprise country", "random fact",
    "country fact", "tell me a country",
]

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

# Movement commands: spoken phrase -> (vx, vy, vyaw, duration_seconds)
# Uses SPORT_CMD "Move" (1008) with velocity parameters, then StopMove (1003)
# vx = forward/backward (m/s), vy = left/right (m/s), vyaw = rotation (rad/s)
MOVEMENT_COMMANDS = {
    # ── Forward / Backward ──
    "walk forward": (0.3, 0.0, 0.0, 2.0),
    "go forward": (0.3, 0.0, 0.0, 2.0),
    "come here": (0.3, 0.0, 0.0, 2.5),
    "come": (0.3, 0.0, 0.0, 2.5),
    "forward": (0.3, 0.0, 0.0, 2.0),
    "walk": (0.3, 0.0, 0.0, 2.0),
    "walk backward": (-0.3, 0.0, 0.0, 2.0),
    "go back": (-0.3, 0.0, 0.0, 2.0),
    "back up": (-0.3, 0.0, 0.0, 2.0),
    "backward": (-0.3, 0.0, 0.0, 2.0),
    "reverse": (-0.3, 0.0, 0.0, 2.0),

    # ── Lateral ──
    "go left": (0.0, 0.3, 0.0, 1.5),
    "step left": (0.0, 0.3, 0.0, 1.5),
    "go right": (0.0, -0.3, 0.0, 1.5),
    "step right": (0.0, -0.3, 0.0, 1.5),

    # ── Turning ──
    "turn left": (0.0, 0.0, 0.8, 1.5),
    "turn right": (0.0, 0.0, -0.8, 1.5),
    "spin": (0.0, 0.0, 1.5, 3.0),
    "spin around": (0.0, 0.0, 1.5, 3.0),
}

# Spoken responses for movement commands
MOVEMENT_RESPONSES = {
    "walk forward": "Walking forward!",
    "go forward": "On my way!",
    "come here": "Coming to you!",
    "come": "Coming!",
    "forward": "Moving forward!",
    "walk": "Let's go for a walk!",
    "walk backward": "Backing up!",
    "go back": "Going back!",
    "back up": "Beep beep beep! Backing up!",
    "backward": "Walking backward!",
    "reverse": "Reversing!",
    "go left": "Stepping left!",
    "step left": "Stepping left!",
    "go right": "Stepping right!",
    "step right": "Stepping right!",
    "turn left": "Turning left!",
    "turn right": "Turning right!",
    "spin": "Wheee! Spinning!",
    "spin around": "Watch me spin!",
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

    Supports:
    - Built-in commands (greetings, jokes, time, tricks)
    - Choreographed performances (YMCA, Yakko's World)
    - Geography Buddy Mode (country facts, flag quiz)
    - GPT-4 fallback for everything else
    """

    def __init__(self, robot_connection=None):
        """
        Initialize the command router.

        Args:
            robot_connection: Optional UnitreeWebRTCConnection for executing sport commands
        """
        self.robot_connection = robot_connection
        self.sport_cmd_handler = None
        self.choreography_engine = None
        self.geography_buddy: Optional[GeographyBuddy] = None

    def set_sport_command_handler(self, handler: Callable[[int], None]):
        """
        Set a callback for executing sport commands.

        Args:
            handler: Async function that takes a sport command ID
        """
        self.sport_cmd_handler = handler

    def set_choreography_engine(self, engine):
        """Set the choreography engine for performance commands."""
        self.choreography_engine = engine

    def set_geography_buddy(self, buddy: GeographyBuddy):
        """Set the geography buddy for country facts and quiz."""
        self.geography_buddy = buddy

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

    def _handle_movement(self, command_text: str) -> Tuple[Optional[str], Optional[tuple]]:
        """
        Handle movement requests.

        Returns tuple of (response_text, movement_params) where movement_params
        is (vx, vy, vyaw, duration) or None if no movement matched.
        """
        command_lower = command_text.lower().strip()

        # Check longest match first
        sorted_commands = sorted(MOVEMENT_COMMANDS.keys(), key=len, reverse=True)
        for phrase in sorted_commands:
            if phrase in command_lower:
                params = MOVEMENT_COMMANDS[phrase]
                response = MOVEMENT_RESPONSES.get(phrase, "On the move!")
                return response, params

        return None, None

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

    def _check_performance_trigger(self, command_text: str) -> Optional[str]:
        """
        Check if command matches a choreographed performance trigger.

        Returns the routine key (e.g. "ymca") or None.
        """
        # Sort by length (longest first) to match "play ymca" before "ymca"
        sorted_triggers = sorted(PERFORMANCE_TRIGGERS.keys(), key=len, reverse=True)
        for trigger in sorted_triggers:
            if trigger in command_text:
                return PERFORMANCE_TRIGGERS[trigger]
        return None

    def _check_geography_tell(self, command_text: str) -> Optional[str]:
        """
        Check if command is asking about a country.

        Returns the country name or None.
        """
        for prefix in GEOGRAPHY_TELL_PREFIXES:
            if prefix in command_text:
                country_name = command_text.split(prefix, 1)[1].strip()
                # Clean up trailing punctuation
                country_name = country_name.rstrip("?.!")
                if country_name:
                    return country_name
        return None

    def _check_geography_quiz(self, command_text: str) -> bool:
        """Check if command is a quiz trigger."""
        return any(trigger in command_text for trigger in GEOGRAPHY_QUIZ_TRIGGERS)

    def _check_geography_random(self, command_text: str) -> bool:
        """Check if command asks for a random country."""
        return any(trigger in command_text for trigger in GEOGRAPHY_RANDOM_TRIGGERS)

    async def route_command(self, transcribed_text: str) -> Tuple[str, Optional[int]]:
        """
        Route a transcribed command to the appropriate handler.

        Process:
        1. Extract the command from the text
        2. Check for choreographed performances (YMCA, Yakko's World)
        3. Check for geography buddy commands
        4. Check for trick/sport command (before greetings to avoid false matches)
        5. Check for greeting
        6. Check for joke request
        7. Check for time request
        8. Fall back to GPT-4 for general questions

        Args:
            transcribed_text: Text from Whisper API

        Returns:
            Tuple of (response_text, optional_sport_command_id)
            For performances, sport_id is returned as a special marker:
            -1 = performance started (no individual sport command needed)
        """
        command_text, original_text = self._extract_command(transcribed_text)

        logger.info(f"Routing command: '{command_text}'")

        # ── Check for choreographed performances ──
        routine_key = self._check_performance_trigger(command_text)
        if routine_key and self.choreography_engine:
            logger.info(f"Detected performance trigger: {routine_key}")
            # Mark performing BEFORE creating the task so the main
            # listening loop sees it immediately and yields the
            # WebRTC connection. The background task owns the
            # connection from this point until performance ends.
            self.choreography_engine._performing = True
            asyncio.create_task(self._run_performance(routine_key))
            # Return -1 to tell handle_command to skip TTS playback;
            # the choreography engine handles all audio from here.
            return f"Performance {routine_key} started", -1

        # ── Check for geography quiz answer (if quiz is active) ──
        if self.geography_buddy and self.geography_buddy.quiz_active:
            logger.info("Quiz active, checking answer")
            response, sport_id = await self.geography_buddy.check_answer(command_text)
            return response, sport_id

        # ── Check for geography commands ──
        if self.geography_buddy:
            # "quiz me" / "flag quiz"
            if self._check_geography_quiz(command_text):
                logger.info("Detected geography quiz trigger")
                response = await self.geography_buddy.start_quiz()
                return response, 1004  # stand up

            # "random country"
            if self._check_geography_random(command_text):
                logger.info("Detected random country request")
                response, sport_id = await self.geography_buddy.random_country()
                return response, sport_id

            # "tell me about Japan"
            country_name = self._check_geography_tell(command_text)
            if country_name:
                logger.info(f"Detected geography tell: {country_name}")
                response, sport_id = await self.geography_buddy.tell_about(country_name)
                return response, sport_id

        # ── Check for movement commands (walk, turn, etc.) ──
        # Movement is checked before tricks so "walk forward" isn't missed
        response, move_params = self._handle_movement(command_text)
        if move_params is not None:
            logger.info(f"Detected movement: vx={move_params[0]}, vy={move_params[1]}, vyaw={move_params[2]}, dur={move_params[3]}s")
            # Return movement params as a special sport_id marker: -2
            # The voice_bot will check for this and call the movement handler
            # Store params on the router so voice_bot can retrieve them
            self._pending_movement = move_params
            return response, -2

        # ── Check for trick/sport commands ──
        # Tricks must be checked before greetings because "hello", "hi", "hey"
        # appear in both greeting keywords and sport commands. We want "sit" to
        # trigger the sit trick even if the transcription also contains "hey"
        # from repeated wake words (e.g. "sit. hey sit. hey sit.")
        response, sport_id = self._handle_trick(command_text)
        if sport_id is not None:
            logger.info(f"Detected trick: {sport_id}")
            return response, sport_id

        # ── Check for greetings (only if no trick matched) ──
        greeting_keywords = ["hello", "hi", "hey", "greetings", "howdy"]
        if any(keyword in command_text for keyword in greeting_keywords):
            logger.info("Detected greeting")
            return self._handle_greeting(), None

        # ── Check for joke request ──
        joke_keywords = ["joke", "funny", "make me laugh", "tell me a joke"]
        if any(keyword in command_text for keyword in joke_keywords):
            logger.info("Detected joke request")
            return self._handle_joke(), None

        # ── Check for time request ──
        time_keywords = ["time", "what time", "what's the time"]
        if any(keyword in command_text for keyword in time_keywords):
            logger.info("Detected time request")
            return self._handle_time(), None

        # ── Fall back to GPT-4 for general questions ──
        logger.info("No built-in command matched, using GPT-4")
        response = await self._handle_general_question(original_text)
        return response, None

    async def _run_performance(self, routine_key: str):
        """Run a choreographed performance in the background."""
        try:
            logger.info(f"Background performance task started: {routine_key}")
            result = await self.choreography_engine.perform(routine_key)
            if not result["success"]:
                logger.error(f"Performance failed: {result['message']}")
            else:
                logger.info(f"Performance completed successfully: {routine_key}")
        except Exception as e:
            logger.error(f"Performance error: {e}")
            import traceback
            traceback.print_exc()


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
