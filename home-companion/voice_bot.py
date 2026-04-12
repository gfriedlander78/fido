# -*- coding: utf-8 -*-
"""
Fido Home Companion - Voice Bot Main Entry Point (Go2 WebRTC Edition)

This is the main orchestrator that ties all voice components together:

1. Connects to Go2 robot via WebRTC (at 192.168.123.161)
2. Continuously listens to the Go2's microphone
3. Waits for wake word ("Fido" or "Hey Fido")
4. Records command when wake word detected
5. Transcribes with Whisper API
6. Routes command and generates response
7. Speaks response via TTS API on Go2's speaker
8. Repeats indefinitely

This runs on the Jetson Orin NX (Python 3.8) and communicates with
the Unitree Go2 EDU Plus robot dog's main board via WebRTC.

Usage:
    # Start the voice bot (runs forever)
    python voice_bot.py

    # Run with debug logging
    DEBUG_MODE=true python voice_bot.py

Configuration:
    Edit voice_config.py to adjust:
    - GO2_IP: Robot IP address
    - Wake word thresholds
    - OpenAI API settings
    - Dog personality

Environment Variables:
    OPENAI_API_KEY - Required. Your OpenAI API key
    DEBUG_MODE - Set to 'true' for verbose logging
    DOG_NAME - Optional. Custom name for the dog (default: Fido)
    GO2_IP - Robot's IP address (default: 192.168.123.161)
"""

import asyncio
import json
import logging
import signal
import sys
from dotenv import load_dotenv

# Import voice modules
from voice_config import (
    DOG_NAME,
    DEBUG_MODE,
    WAKE_WORDS,
    validate_config,
)
from voice_module import (
    connect_to_go2,
    ensure_connection,
    record_command,
    transcribe_audio,
    text_to_speech,
    play_audio_on_go2,
)
from voice_commands import process_voice_command, get_router, init_router
from unitree_webrtc_connect import RTC_TOPIC, SPORT_CMD
from media_player import MediaPlayer
from choreography import ChoreographyEngine
from geography_buddy import GeographyBuddy

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.DEBUG if DEBUG_MODE else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────────────────
# Voice Bot State Machine
# ────────────────────────────────────────────────────────────────────────────────

class FidoVoiceBot:
    """
    Main voice bot class.

    Handles the continuous loop of:
    1. Listening to Go2 microphone
    2. Detecting wake word
    3. Recording command
    4. Processing and responding
    """

    def __init__(self):
        """Initialize the voice bot."""
        self.running = True
        self.go2_connection = None
        self.media_player = None
        self.choreography_engine = None
        self.geography_buddy = None
        self.setup_signal_handlers()

    def setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown."""
        def signal_handler(sig, frame):
            logger.info("\nShutting down gracefully...")
            self.running = False
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    async def speak(self, text: str):
        """
        Speak text through the Go2's speaker via TTS.

        This is passed as a callback to the choreography engine
        and geography buddy so they can make Fido talk.
        """
        try:
            tts_audio = await text_to_speech(text)
            if tts_audio and self.go2_connection:
                # Reconnect if needed (connection may have dropped)
                self.go2_connection = await ensure_connection(self.go2_connection)
                # Keep media player's connection in sync so song playback
                # doesn't use a stale/dead reference
                if self.media_player:
                    self.media_player.update_connection(self.go2_connection)
                await play_audio_on_go2(self.go2_connection, tts_audio)
        except Exception as e:
            logger.error(f"Speak failed: {e}")

    async def initialize(self):
        """Initialize the bot, connect to Go2, and set up all modules."""
        try:
            logger.info(f"Initializing {DOG_NAME} voice bot...")
            validate_config()

            # Connect to Go2 robot
            self.go2_connection = await connect_to_go2()
            logger.info("✓ Connected to Go2")

            # Initialize media player for local MP3 playback
            self.media_player = MediaPlayer(self.go2_connection)
            self.media_player.ensure_media_dir()
            logger.info(f"✓ Media player ready (songs dir: {self.media_player.media_dir})")
            available_songs = self.media_player.list_songs()
            if available_songs:
                logger.info(f"  Available songs: {', '.join(available_songs)}")
            else:
                logger.info("  No songs found yet. Add MP3s to the media directory.")

            # Initialize choreography engine
            self.choreography_engine = ChoreographyEngine(
                sport_command_fn=self.execute_sport_command,
                speak_fn=self.speak,
                media_player=self.media_player,
            )
            logger.info("✓ Choreography engine ready")

            # Initialize geography buddy
            self.geography_buddy = GeographyBuddy(
                speak_fn=self.speak,
                sport_command_fn=self.execute_sport_command,
            )
            logger.info(f"✓ Geography buddy ready ({len(self.geography_buddy.get_all_country_names())} countries)")

            # Wire everything into the command router
            router = init_router(self.go2_connection)
            router.set_sport_command_handler(self.execute_sport_command)
            router.set_choreography_engine(self.choreography_engine)
            router.set_geography_buddy(self.geography_buddy)
            logger.info("✓ Command router configured")

            logger.info("✓ Bot initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            raise

    async def detect_wake_word(self, transcribed_text: str) -> str:
        """
        Check if transcribed text starts with a wake word.

        Primary wake word is "hey" - short, natural, Whisper always gets it.
        "hey fido" and "fido" also work as legacy options.

        Args:
            transcribed_text: Text from Whisper API

        Returns:
            Cleaned command text without wake word, or None if wake word not found
        """
        text_lower = transcribed_text.lower().strip()
        # Strip leading punctuation Whisper sometimes adds
        text_lower = text_lower.lstrip(",.!?\"' ")

        # Sort wake words longest-first so "hey fido" matches before "hey"
        sorted_wake_words = sorted(WAKE_WORDS, key=len, reverse=True)

        for wake_word in sorted_wake_words:
            ww = wake_word.lower()
            if text_lower.startswith(ww):
                command = text_lower[len(ww):].strip()
                command = command.lstrip(",.!? ")
                if command:  # Only trigger if there's an actual command after the wake word
                    logger.info(f"Wake word detected: '{wake_word}'")
                    logger.info(f"  Command: '{command}'")
                    return command

        logger.info(f"No wake word detected in: '{text_lower}'")
        return None

    async def execute_sport_command(self, sport_id: int):
        """
        Send a sport command to the Go2 via WebRTC data channel.

        This makes the robot physically perform the trick (sit, dance, flip, etc.)
        by publishing a sport API request through the WebRTC connection.

        Args:
            sport_id: The sport command API ID (e.g. 1009 for sit)
        """
        try:
            # Reconnect if needed
            self.go2_connection = await ensure_connection(self.go2_connection)
            if self.media_player:
                self.media_player.update_connection(self.go2_connection)
            logger.info(f"Executing sport command: {sport_id}")
            pub_sub = self.go2_connection.datachannel.pub_sub

            response = await pub_sub.publish_request_new(
                RTC_TOPIC["SPORT_MOD"],
                {"api_id": sport_id}
            )
            logger.info(f"✓ Sport command {sport_id} executed: {response}")

        except Exception as e:
            logger.error(f"Failed to execute sport command {sport_id}: {e}")

    async def execute_movement(self, vx: float, vy: float, vyaw: float, duration: float):
        """
        Send Move commands repeatedly to sustain movement, then stop.

        The Go2's Move API works like a joystick: you must keep sending
        the velocity command at ~200ms intervals or the robot stops.
        A single command does essentially nothing.

        Args:
            vx: Forward/backward velocity (m/s). Positive = forward.
            vy: Left/right velocity (m/s). Positive = left.
            vyaw: Rotational velocity (rad/s). Positive = counter-clockwise.
            duration: How long to move before stopping (seconds).
        """
        try:
            pub_sub = self.go2_connection.datachannel.pub_sub

            # Make sure the robot is standing first
            logger.info("Ensuring robot is standing before movement...")
            await pub_sub.publish_request_new(
                RTC_TOPIC["SPORT_MOD"],
                {"api_id": SPORT_CMD["StandUp"]}
            )
            await asyncio.sleep(1.0)

            # Send Move command repeatedly like a joystick (~5 times/sec)
            interval = 0.2  # 200ms between commands
            elapsed = 0.0
            move_payload = {
                "api_id": SPORT_CMD["Move"],
                "parameter": json.dumps({"x": vx, "y": vy, "z": vyaw})
            }

            logger.info(f"Moving: vx={vx}, vy={vy}, vyaw={vyaw} for {duration}s (repeating every {interval}s)")

            while elapsed < duration:
                await pub_sub.publish_request_new(
                    RTC_TOPIC["SPORT_MOD"],
                    move_payload
                )
                await asyncio.sleep(interval)
                elapsed += interval

            # Stop
            logger.info("Stopping movement")
            await pub_sub.publish_request_new(
                RTC_TOPIC["SPORT_MOD"],
                {"api_id": SPORT_CMD["StopMove"]}
            )
            logger.info("✓ Movement complete")

        except Exception as e:
            logger.error(f"Movement failed: {e}")
            # Try to stop anyway
            try:
                pub_sub = self.go2_connection.datachannel.pub_sub
                await pub_sub.publish_request_new(
                    RTC_TOPIC["SPORT_MOD"],
                    {"api_id": SPORT_CMD["StopMove"]}
                )
            except Exception:
                pass

    async def handle_command(self, command_text: str) -> bool:
        """
        Process a voice command.

        Flow:
        1. Route command and get response
        2. Generate TTS audio
        3. Play response on Go2 speaker

        Args:
            command_text: The user's command (wake word already removed)

        Returns:
            True if successful, False otherwise
        """
        try:
            # Route the command and get response + optional sport command ID
            response_text, sport_id = await process_voice_command(command_text)

            if not response_text:
                logger.warning("No response generated")
                return False

            logger.info(f"Response: '{response_text}'")

            # If a performance just started (sport_id == -1), don't play
            # TTS here. The choreography engine owns the WebRTC
            # connection now and will handle all audio itself.
            if sport_id == -1:
                logger.info("Performance launched, skipping TTS (choreography owns audio)")
                return True

            # Generate TTS audio
            tts_audio = await text_to_speech(response_text)
            if not tts_audio:
                logger.warning("TTS generation failed")
                return False

            # Reconnect if the WebRTC connection dropped during API calls
            self.go2_connection = await ensure_connection(self.go2_connection)

            # Play audio on Go2 speaker
            await asyncio.sleep(0.5)  # Brief pause before speaking
            success = await play_audio_on_go2(self.go2_connection, tts_audio)

            if success:
                logger.info("✓ Response played successfully")

                # Execute the physical action on the robot
                # sport_id == -1 means a performance is running (handles its own tricks)
                # sport_id == -2 means a movement command (walk, turn, etc.)
                if sport_id and sport_id == -2:
                    router = get_router()
                    move_params = getattr(router, '_pending_movement', None)
                    if move_params:
                        await asyncio.sleep(0.3)
                        await self.execute_movement(*move_params)
                        router._pending_movement = None
                elif sport_id and sport_id > 0:
                    await asyncio.sleep(0.5)  # Brief pause after speaking
                    await self.execute_sport_command(sport_id)

                return True
            else:
                logger.warning("Audio playback failed")
                return False

        except Exception as e:
            logger.error(f"Error handling command: {e}")
            return False

    async def listen_and_respond(self):
        """
        Main listening loop.

        Continuously:
        1. Listens to Go2 microphone
        2. Transcribes audio
        3. Checks for wake word
        4. Processes command if wake word found
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"  {DOG_NAME} Voice Bot Ready!")
        logger.info(f"  Listening for wake words: {', '.join(WAKE_WORDS)}")
        logger.info(f"{'='*80}\n")

        iteration = 0

        while self.running:
            try:
                # If a choreographed performance is running, don't listen.
                # The Go2 can't record from its mic and play audio at the
                # same time over WebRTC, so we yield the connection to the
                # performance and check back every second.
                if self.choreography_engine and self.choreography_engine.is_performing:
                    logger.info("Performance in progress, pausing listener...")
                    while (self.choreography_engine.is_performing and self.running):
                        await asyncio.sleep(1)
                    logger.info("Performance finished, resuming listener")
                    # Give the Go2 a moment to settle after the performance
                    await asyncio.sleep(2)

                iteration += 1
                logger.info(f"\n--- Listening Cycle {iteration} ---")

                # Make sure WebRTC connection is still alive before recording
                self.go2_connection = await ensure_connection(self.go2_connection)
                if self.media_player:
                    self.media_player.update_connection(self.go2_connection)

                # Record audio from Go2 microphone
                # Waits for speech, then records until silence (or 15s timeout)
                audio_bytes = await record_command(
                    self.go2_connection,
                    timeout_seconds=15,
                    on_recording_started=lambda: logger.info("Recording...")
                )

                if not audio_bytes:
                    # No speech detected, just loop again quietly
                    continue

                # Transcribe the audio
                transcribed_text = await transcribe_audio(audio_bytes)

                if not transcribed_text:
                    logger.warning("Transcription failed, continuing...")
                    continue

                logger.info(f"Transcribed: '{transcribed_text}'")

                # Check for wake word
                command_text = await self.detect_wake_word(transcribed_text)

                if not command_text:
                    # Wake word not found, continue listening
                    logger.info("Continuing to listen...")
                    continue

                # Process the command
                logger.info("Processing command...")
                await self.handle_command(command_text)

                logger.info("Ready for next command")

            except KeyboardInterrupt:
                logger.info("Interrupted by user")
                self.running = False
                break

            except Exception as e:
                logger.error(f"Error in listen loop: {e}")
                import traceback
                traceback.print_exc()
                logger.info("Recovering and continuing...")
                await asyncio.sleep(2)

    async def run(self):
        """
        Main entry point for the bot.

        Initializes and runs the main listening loop.
        """
        try:
            await self.initialize()
            await self.listen_and_respond()

        except KeyboardInterrupt:
            logger.info("\nShutting down...")

        except Exception as e:
            logger.error(f"Fatal error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

        finally:
            # Cleanup
            if self.go2_connection:
                try:
                    # TODO: Add proper disconnect method if available
                    logger.info("Disconnecting from Go2...")
                except:
                    pass


# ────────────────────────────────────────────────────────────────────────────────
# Entry Point
# ────────────────────────────────────────────────────────────────────────────────

async def main():
    """Main async entry point."""
    bot = FidoVoiceBot()
    await bot.run()


if __name__ == "__main__":
    logger.info(f"Starting {DOG_NAME} Voice Bot (Go2 WebRTC Edition)")
    logger.info("Press Ctrl+C to stop")

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
