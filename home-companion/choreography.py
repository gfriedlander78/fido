"""
Choreography Engine for Fido

Runs timed dance routines synchronized to music. Each routine is a list
of (timestamp, sport_command_id, description) tuples. The engine fires
sport commands via WebRTC at the right moment while music plays concurrently.

Includes built-in routines for:
- YMCA (Village People)
- Yakko's World (Animaniacs)

Adding a new routine:
1. Define a CHOREOGRAPHY list with (time_sec, sport_id, label) tuples
2. Create a RoutineConfig with song filename, duration, intro/outro text
3. Register it in ROUTINES dict

Usage:
    engine = ChoreographyEngine(go2_connection, media_player)
    await engine.perform("ymca")
    await engine.perform("yakkos_world")
"""

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Callable, Awaitable

logger = logging.getLogger(__name__)

# Sport command IDs (from unitree_webrtc_connect constants)
SIT = 1009
STAND_UP = 1004
LIE_DOWN = 1005
STOP_MOVE = 1003
RECOVER = 1006
HELLO = 1016       # wave
HEART = 1036       # finger heart
STRETCH = 1017
WIGGLE = 1033      # butt shake
ROLL_OVER = 1021
BOW = 1029         # scrape/bow
POUNCE = 1032
JUMP = 1031
FRONT_FLIP = 1030
BACK_FLIP = 1044
DANCE1 = 1022
DANCE2 = 1023
MOONWALK = 1305
HANDSTAND = 1301
BOUND = 1304
CROSS_STEP = 1302


@dataclass
class RoutineConfig:
    """Configuration for a choreographed routine."""
    name: str
    song_file: str               # filename in media dir (e.g. "ymca.mp3")
    duration: int                # total performance duration in seconds
    intro_lines: List[str]       # spoken before the song starts
    outro_lines: List[str]       # spoken after the song ends
    choreography: List[Tuple[int, int, str]]  # (time_sec, sport_id, label)
    intro_sport_id: Optional[int] = None      # optional trick before song
    outro_sport_id: Optional[int] = None      # optional trick after song


# ── YMCA Choreography ────────────────────────────────────────────────────────
# Song structure (~3:40 total, we'll do ~120 seconds):
#   0:00 - 0:10  Intro instrumental
#   0:10 - 0:35  "Young man, there's no need to feel down..."
#   0:36 - 0:55  "Y-M-C-A!" first chorus
#   0:55 - 1:15  Second verse
#   1:15 - 1:35  "Y-M-C-A!" second chorus
#   1:35 - 1:55  Bridge / energy build
#   1:55 - 2:00  Final chorus hit

YMCA_CHOREOGRAPHY = [
    # Intro instrumental, get hyped
    (0,   STAND_UP,    "Stand up, get ready"),
    (3,   STRETCH,     "Warm-up stretch"),
    (7,   WIGGLE,      "Butt wiggle to the beat"),

    # "Young man, there's no need to feel down..."
    (12,  DANCE1,      "Start grooving, verse 1"),
    (20,  HELLO,       "Wave to the crowd"),
    (26,  CROSS_STEP,  "Fancy footwork"),
    (32,  DANCE2,      "Build energy"),

    # First "Y-M-C-A!" chorus
    (36,  JUMP,        "Y!"),
    (38,  HELLO,       "M! (wave high)"),
    (40,  DANCE1,      "C! (dance it)"),
    (42,  HEART,       "A! (heart)"),
    (45,  DANCE2,      "Full dance, chorus energy"),
    (50,  WIGGLE,      "Wiggle through chorus"),

    # Second verse
    (56,  MOONWALK,    "Moonwalk, smooth moves"),
    (64,  BOUND,       "Bounding with energy"),
    (70,  DANCE1,      "Keep the groove"),

    # Second "Y-M-C-A!" chorus
    (76,  JUMP,        "Y!"),
    (78,  HELLO,       "M!"),
    (80,  DANCE2,      "C!"),
    (82,  HEART,       "A!"),
    (85,  FRONT_FLIP,  "Flip for the chorus!"),
    (90,  DANCE1,      "Dance it out"),

    # Bridge, build to finale
    (96,  HANDSTAND,   "Handstand, show off"),
    (102, MOONWALK,    "Moonwalk reprise"),
    (108, BOUND,       "Bounding to the finish"),

    # Final chorus hit
    (112, JUMP,        "Final Y!"),
    (114, HELLO,       "Final M!"),
    (116, DANCE1,      "Final C!"),
    (118, HEART,       "Final A!"),
]

YMCA_CONFIG = RoutineConfig(
    name="YMCA",
    song_file="ymca.m4a",
    duration=120,
    intro_lines=[
        "Stand back! It's showtime!",
        "It's fun to stay at the Y-M-C-A! Let's do this!",
    ],
    outro_lines=[
        "Y-M-C-A! That was awesome! Who wants to go again?",
    ],
    choreography=YMCA_CHOREOGRAPHY,
    intro_sport_id=STAND_UP,
    outro_sport_id=BOW,
)


# ── Yakko's World Choreography ───────────────────────────────────────────────
# Song structure (~2:00):
#   0:00 - 0:05  Intro ("And now, the nations of the world...")
#   0:05 - 0:25  North/South America (fast, bouncy)
#   0:25 - 0:50  Europe (rapid fire)
#   0:50 - 1:10  Africa (keeps going)
#   1:10 - 1:30  Asia (building energy)
#   1:30 - 1:45  Middle East + Pacific
#   1:45 - 2:00  Finale ("...and every country!")

YAKKOS_WORLD_CHOREOGRAPHY = [
    # Intro
    (0,   STAND_UP,    "Stand for the anthem of countries"),
    (3,   HELLO,       "Wave, Yakko style"),

    # Americas, bouncy energy
    (6,   DANCE1,      "United States, Canada, Mexico, Panama..."),
    (12,  JUMP,        "Haiti, Jamaica, Peru!"),
    (16,  WIGGLE,      "Wiggle through the Caribbean"),
    (22,  DANCE2,      "Republic Dominican, Cuba..."),

    # Europe, rapid fire, lots of quick moves
    (26,  CROSS_STEP,  "United Kingdom, Luxembourg, and..."),
    (30,  BOUND,       "Bounding through Europe"),
    (34,  DANCE1,      "France, England, Denmark, and Spain"),
    (38,  MOONWALK,    "Moonwalk across the continent"),
    (42,  WIGGLE,      "Norway and Sweden"),
    (46,  DANCE2,      "Poland and Czechoslovakia"),

    # Africa, sustained energy
    (50,  JUMP,        "Jump into Africa"),
    (54,  DANCE1,      "Sudan, South Africa, and..."),
    (58,  POUNCE,      "Pounce, Kenya!"),
    (62,  BOUND,       "Bounding, lots of countries"),
    (66,  CROSS_STEP,  "Cross-stepping through the Sahara"),
    (70,  DANCE2,      "Keeping up with Yakko"),

    # Asia, building to climax
    (74,  STRETCH,     "Stretch into Asia"),
    (78,  DANCE1,      "China, Korea, Japan"),
    (82,  FRONT_FLIP,  "Flip for Mongolia!"),
    (86,  MOONWALK,    "Moonwalk through India"),
    (90,  WIGGLE,      "Wiggle, Vietnam, Thailand"),

    # Middle East + Pacific
    (94,  DANCE2,      "Borneo and the Philippines"),
    (98,  JUMP,        "Malaysia! Jump!"),
    (102, HANDSTAND,   "Australia, handstand down under"),
    (106, DANCE1,      "Sumatra and New Guinea"),

    # Finale
    (110, BACK_FLIP,   "Backflip for the big finish!"),
    (114, DANCE2,      "EVERY COUNTRY!"),
    (118, HEART,       "Heart for all the countries"),
    (120, BOW,         "Take a bow, Yakko"),
]

YAKKOS_WORLD_CONFIG = RoutineConfig(
    name="Yakko's World",
    song_file="yakkos_world.m4a",
    duration=125,
    intro_lines=[
        "Stand back! It's showtime!",
        "Hey Ari! Time to learn every country in the world!",
        "Hit it, Yakko!",
    ],
    outro_lines=[],  # outro is handled specially with a country fact
    choreography=YAKKOS_WORLD_CHOREOGRAPHY,
    intro_sport_id=STAND_UP,
    outro_sport_id=BOW,
)


# ── Fun country facts for Ari (used after Yakko's World) ─────────────────────
COUNTRY_FACTS_FOR_ARI = [
    "Hey Ari! Did you know Japan's flag is called the Hinomaru? It means 'circle of the sun'!",
    "Ari! Nepal is the only country with a flag that isn't a rectangle. It has two triangles!",
    "Did you know, Ari? Brazil's flag has 27 stars on it, one for each state!",
    "Here's a cool one, Ari. Switzerland's flag is a perfect square, just like the Vatican's!",
    "Ari! Canada's maple leaf flag was only adopted in 1965. Before that they used a different one!",
    "Did you know Mozambique has an AK-47 on its flag? It's the only country with a modern weapon on it!",
    "Ari! The flag of Bhutan has a dragon on it called the Thunder Dragon!",
    "Here's a fun one. Jamaica is the only flag with no red, white, or blue on it!",
    "Ari! Denmark has the oldest flag still in use. It's been around since 1219!",
    "Did you know Wales has a dragon on its flag too? A big red one!",
    "Ari! Libya once had a flag that was just solid green. Nothing else on it!",
    "The flag of Kiribati has a bird flying over the ocean at sunrise. So cool!",
    "Ari! Mexico's flag has an eagle eating a snake on a cactus. That's an Aztec legend!",
    "Did you know South Korea's flag has symbols from an ancient philosophy called the I Ching?",
    "Ari! The flag of Barbados has a trident on it, like Aquaman's weapon!",
    "Cambodia is one of the only countries with a building on its flag: Angkor Wat!",
    "Ari! Antarctica doesn't have an official flag because no country owns it!",
    "The flag of Belize has two men on it. It's the only flag with people of different skin colors!",
    "Ari! The colors on the flag of Italy are inspired by the French flag. Green for hope, white for faith, red for love!",
    "Did you know the dots on the flag of Tuvalu show the positions of the nine islands?",
]


# ── Routine Registry ──────────────────────────────────────────────────────────
ROUTINES = {
    "ymca": YMCA_CONFIG,
    "yakkos_world": YAKKOS_WORLD_CONFIG,
    "yakko": YAKKOS_WORLD_CONFIG,        # alias
    "yakkos world": YAKKOS_WORLD_CONFIG,  # alias
}


class ChoreographyEngine:
    """
    Runs choreographed dance routines synchronized to music.

    Coordinates between the MediaPlayer (for audio) and WebRTC
    sport commands (for physical tricks) to create timed performances.
    """

    def __init__(
        self,
        sport_command_fn: Callable[[int], Awaitable[None]],
        speak_fn: Callable[[str], Awaitable[None]],
        media_player=None,
    ):
        """
        Args:
            sport_command_fn: Async function to execute a sport command by ID
            speak_fn: Async function to speak text through Go2 speaker (TTS)
            media_player: MediaPlayer instance for playing songs
        """
        self.execute_sport = sport_command_fn
        self.speak = speak_fn
        self.media_player = media_player
        self._performing = False
        self._cancelled = False

    @property
    def is_performing(self) -> bool:
        return self._performing

    def cancel(self):
        """Cancel the current performance."""
        self._cancelled = True
        if self.media_player:
            self.media_player.stop()

    async def _run_choreography(self, choreography: List[Tuple[int, int, str]]):
        """
        Execute a timed sequence of sport commands.

        Each entry is (time_offset_seconds, sport_command_id, label).
        Commands fire at the specified time offset from the start.
        """
        start_time = asyncio.get_event_loop().time()

        for cue_time, sport_id, label in choreography:
            if self._cancelled:
                break

            # Wait until it's time for this cue
            elapsed = asyncio.get_event_loop().time() - start_time
            wait_time = cue_time - elapsed
            if wait_time > 0:
                await asyncio.sleep(wait_time)

            if self._cancelled:
                break

            logger.info(f"  [{cue_time:3d}s] {label} (sport_id={sport_id})")
            try:
                await self.execute_sport(sport_id)
            except Exception as e:
                logger.error(f"  Sport command failed at {cue_time}s: {e}")

    async def perform(self, routine_name: str) -> dict:
        """
        Perform a choreographed routine.

        Plays the intro speech, starts music + dance concurrently,
        then delivers the outro.

        Args:
            routine_name: Key from ROUTINES dict (e.g. "ymca", "yakkos_world")

        Returns:
            dict with success status and message
        """
        routine_name_lower = routine_name.lower().strip()
        config = ROUTINES.get(routine_name_lower)

        if not config:
            available = ", ".join(ROUTINES.keys())
            return {
                "success": False,
                "message": f"I don't know that routine. I know: {available}",
            }

        if self._performing:
            return {
                "success": False,
                "message": "I'm already performing! Wait till I'm done.",
            }

        self._performing = True
        self._cancelled = False

        try:
            logger.info(f"Starting performance: {config.name}")

            # ── Intro ──
            if config.intro_sport_id:
                await self.execute_sport(config.intro_sport_id)
                await asyncio.sleep(0.5)

            for line in config.intro_lines:
                logger.info(f"Speaking intro line: '{line}'")
                await self.speak(line)
                logger.info(f"Intro line done: '{line}'")
                await asyncio.sleep(1.5)

            # ── Song + Choreography (concurrent) ──
            song_started = False
            if self.media_player:
                song_path = self.media_player.get_song_path(config.song_file)
                if song_path:
                    song_started = await self.media_player.play(
                        config.song_file, duration=config.duration,
                        method="local"
                    )
                else:
                    logger.warning(
                        f"Song file not found: {config.song_file}. "
                        f"Dancing without music!"
                    )
                    await self.speak(
                        "I'd play the song but someone forgot to download it! "
                        "I'll dance anyway!"
                    )
                    await asyncio.sleep(1)

            # Run choreography (music is already playing in background via mpv)
            await self._run_choreography(config.choreography)

            # Wait for song to finish if it's still going
            if song_started and self.media_player:
                await self.media_player.wait_for_finish()

            # ── Outro ──
            await asyncio.sleep(1)

            if config.outro_sport_id:
                await self.execute_sport(config.outro_sport_id)
                await asyncio.sleep(0.5)

            # Special outro for Yakko's World: random country fact for Ari
            if routine_name_lower in ("yakkos_world", "yakko", "yakkos world"):
                fact = random.choice(COUNTRY_FACTS_FOR_ARI)
                await self.speak(fact)
            else:
                for line in config.outro_lines:
                    await self.speak(line)
                    await asyncio.sleep(1)

            logger.info(f"Performance complete: {config.name}")

            return {
                "success": True,
                "message": f"{config.name} performance complete!",
            }

        except Exception as e:
            logger.error(f"Performance error: {e}")
            return {
                "success": False,
                "message": f"Something went wrong during {config.name}: {e}",
            }

        finally:
            self._performing = False
            self._cancelled = False


def get_routine_names() -> list:
    """Get list of available routine names (no aliases)."""
    seen = set()
    names = []
    for key, config in ROUTINES.items():
        if config.name not in seen:
            seen.add(config.name)
            names.append(key)
    return names
