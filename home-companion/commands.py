"""
Fido command catalog and sport-map resolution.

The Go2 has two api_id spaces on the same `rt/api/sport/request` topic:

* ``SPORT_CMD``      - "normal" mode (older firmware, or robots switched out of MCF)
* ``SPORT_CMD_MCF``  - Multi-Control Framework, used on firmware 1.1.7+

Basic commands (sit, stand, hello, dance...) share ids. A handful of tricks
differ (BackFlip 1044 vs 2043, Handstand 1301 vs 2044, CrossStep 1302 vs 2051)
and some only exist in one map. So the portal never sends raw ids: it sends a
stable command *key* (``"sit"``, ``"back_flip"``) and we resolve the id from
whichever map the robot is actually using.

Ids are read from the installed ``unitree_webrtc_connect`` package at runtime.
The fallback tables below are a copy of 2.3.0's constants, used only when the
SDK isn't importable (laptop dev / simulation), so the portal still renders.

This module has no SDK or web dependencies so it can be unit-tested anywhere.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

NORMAL = "normal"
MCF = "mcf"
UNKNOWN = "unknown"
SPORT_MAP_MODES = (NORMAL, MCF)


@dataclass(frozen=True)
class Command:
    key: str
    label: str
    icon: str
    group: str
    # SDK constant name in each map. None = not available in that map.
    normal: Optional[str]
    mcf: Optional[str]
    # Flips/jumps etc. The portal asks for a confirm before sending these.
    caution: bool = False


# Order here is the order the portal shows them in.
CATALOG: Tuple[Command, ...] = (
    # Posture / safety
    Command("stand", "Stand Up", "🧍", "posture", "StandUp", "StandUp"),
    Command("sit", "Sit", "🪑", "posture", "Sit", "Sit"),
    Command("rise", "Rise", "🔼", "posture", "RiseSit", "RiseSit"),
    Command("down", "Lie Down", "😴", "posture", "StandDown", "StandDown"),
    Command("balance", "Balance", "⚖️", "posture", "BalanceStand", "BalanceStand"),
    Command("stop", "Stay", "✋", "posture", "StopMove", "StopMove"),
    Command("recover", "Recover", "🆙", "posture", "RecoveryStand", "RecoveryStand"),
    Command("damp", "Go Limp", "🫠", "posture", "Damp", "Damp", caution=True),
    # Greetings
    Command("hello", "Wave", "👋", "greetings", "Hello", "Hello"),
    Command("heart", "Heart", "💖", "greetings", "FingerHeart", "Heart"),
    Command("bow", "Bow", "🎩", "greetings", "Scrape", "Scrape"),
    Command("happy", "Happy", "😄", "greetings", "Content", "Content"),
    Command("pose", "Pose", "📸", "greetings", "Pose", "Pose"),
    Command("stretch", "Stretch", "🧘", "greetings", "Stretch", "Stretch"),
    # Dance
    Command("dance1", "Dance 1", "💃", "dance", "Dance1", "Dance1"),
    Command("dance2", "Dance 2", "🕺", "dance", "Dance2", "Dance2"),
    Command("wiggle", "Wiggle", "🍑", "dance", "WiggleHips", None),
    Command("moonwalk", "Moonwalk", "🌙", "dance", "MoonWalk", None),
    Command("cross_step", "Cross Step", "🦶", "dance", "CrossStep", "CrossStep"),
    Command("side_step", "Side Step", "👟", "dance", "OnesidedStep", None),
    # Stunts
    Command("jump", "Jump", "⬆️", "stunts", "FrontJump", "FrontJump", caution=True),
    Command("pounce", "Pounce", "🐾", "stunts", "FrontPounce", "FrontPounce", caution=True),
    Command("front_flip", "Front Flip", "🤸", "stunts", "FrontFlip", "FrontFlip", caution=True),
    Command("back_flip", "Back Flip", "🔄", "stunts", "BackFlip", "BackFlip", caution=True),
    Command("left_flip", "Left Flip", "↩️", "stunts", "LeftFlip", "LeftFlip", caution=True),
    Command("handstand", "Handstand", "🤙", "stunts", "Handstand", "HandStand", caution=True),
    Command("bound", "Bound", "🦘", "stunts", "Bound", None, caution=True),
)

GROUP_LABELS = {
    "posture": "Basics",
    "greetings": "Greetings",
    "dance": "Dance",
    "stunts": "Stunts",
}

BY_KEY: Dict[str, Command] = {c.key: c for c in CATALOG}


# ── Fallback copies of unitree_webrtc_connect 2.3.0 constants (sim only) ──────
_FALLBACK_SPORT_CMD = {
    "Damp": 1001, "BalanceStand": 1002, "StopMove": 1003, "StandUp": 1004,
    "StandDown": 1005, "RecoveryStand": 1006, "Move": 1008, "Sit": 1009,
    "RiseSit": 1010, "BodyHeight": 1013, "SpeedLevel": 1015, "Hello": 1016,
    "Stretch": 1017, "ContinuousGait": 1019, "Content": 1020, "Wallow": 1021,
    "Dance1": 1022, "Dance2": 1023, "Pose": 1028, "Scrape": 1029,
    "FrontFlip": 1030, "FrontJump": 1031, "FrontPounce": 1032,
    "WiggleHips": 1033, "FingerHeart": 1036, "LeftFlip": 1042,
    "BackFlip": 1044, "Handstand": 1301, "CrossStep": 1302,
    "OnesidedStep": 1303, "Bound": 1304, "MoonWalk": 1305,
}
_FALLBACK_SPORT_CMD_MCF = {
    "Damp": 1001, "BalanceStand": 1002, "StopMove": 1003, "StandUp": 1004,
    "StandDown": 1005, "RecoveryStand": 1006, "Move": 1008, "Sit": 1009,
    "RiseSit": 1010, "SpeedLevel": 1015, "Hello": 1016, "Stretch": 1017,
    "ContinuousGait": 1019, "Content": 1020, "Dance1": 1022, "Dance2": 1023,
    "Pose": 1028, "Scrape": 1029, "FrontFlip": 1030, "FrontJump": 1031,
    "FrontPounce": 1032, "Heart": 1036, "LeftFlip": 2041, "BackFlip": 2043,
    "HandStand": 2044, "CrossStep": 2051,
}


def load_sport_maps() -> Tuple[Dict[str, int], Dict[str, int], bool]:
    """Return (normal_map, mcf_map, from_sdk)."""
    try:
        from unitree_webrtc_connect.constants import SPORT_CMD, SPORT_CMD_MCF
        return dict(SPORT_CMD), dict(SPORT_CMD_MCF), True
    except Exception:  # ImportError, or the SDK's aiortc import blowing up
        return dict(_FALLBACK_SPORT_CMD), dict(_FALLBACK_SPORT_CMD_MCF), False


class SportMaps:
    """Resolves command keys and legacy normal-mode ids against the active map."""

    def __init__(self, normal: Dict[str, int], mcf: Dict[str, int]):
        self.normal = normal
        self.mcf = mcf
        self._normal_id_to_key = {}
        for c in CATALOG:
            if c.normal and c.normal in normal:
                self._normal_id_to_key[normal[c.normal]] = c.key

    def id_for(self, key: str, mode: str) -> Optional[int]:
        """Sport api_id for a command key, or None if unavailable in this mode."""
        cmd = BY_KEY.get(key)
        if cmd is None:
            return None
        if mode == NORMAL:
            return self.normal.get(cmd.normal) if cmd.normal else None
        if mode == MCF:
            return self.mcf.get(cmd.mcf) if cmd.mcf else None
        # UNKNOWN: only allow commands that resolve to the same id either way.
        a = self.normal.get(cmd.normal) if cmd.normal else None
        b = self.mcf.get(cmd.mcf) if cmd.mcf else None
        return a if (a is not None and a == b) else None

    def named_id(self, sdk_name: str, mode: str) -> Optional[int]:
        """Id for a raw SDK constant name like "Move" or "BodyHeight"."""
        if mode == MCF:
            return self.mcf.get(sdk_name)
        if mode == NORMAL:
            return self.normal.get(sdk_name)
        a, b = self.normal.get(sdk_name), self.mcf.get(sdk_name)
        return a if (a is not None and a == b) else None

    def translate_legacy_id(self, normal_id: int, mode: str) -> Optional[int]:
        """Map a hard-coded normal-mode id (choreography.py) to the active map."""
        key = self._normal_id_to_key.get(normal_id)
        if key is None:
            # Not in the catalog. Only pass it through in normal mode.
            return normal_id if mode == NORMAL else None
        return self.id_for(key, mode)

    def catalog(self, mode: str) -> List[dict]:
        out = []
        for c in CATALOG:
            out.append({
                "key": c.key,
                "label": c.label,
                "icon": c.icon,
                "group": c.group,
                "caution": c.caution,
                "available": self.id_for(c.key, mode) is not None,
            })
        return out


def parse_motion_switcher_mode(response) -> str:
    """
    Best-effort parse of a MOTION_SWITCHER CheckMode (api_id 1001) reply.

    Older firmware answers {"data": {"data": "{\"name\": \"normal\"}"}}.
    NOTE: the reply on 1.1.15 / MCF firmware has not been verified on
    Greg's dog yet. Anything we don't recognize returns UNKNOWN, which keeps
    divergent tricks disabled instead of guessing.
    """
    import json

    try:
        data = response.get("data", {}).get("data")
        if isinstance(data, str):
            data = json.loads(data) if data else {}
        name = str((data or {}).get("name", "")).strip().lower()
    except Exception:
        return UNKNOWN
    if "mcf" in name:
        return MCF
    if name in ("normal", "ai"):
        return NORMAL
    return UNKNOWN
