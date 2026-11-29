"""
Robot link for the Fido daemon.

Owns the single WebRTC session to the Go2 (the dog accepts one client at a
time, so the Unitree phone app must be closed while the daemon is connected).
Everything here runs on the FastAPI/uvicorn event loop: no background threads.

Responsibilities:
  * connect with backoff, notice drops, reconnect
  * decide which sport map (normal vs MCF) the robot is using
  * send sport commands by catalog key, resolved against that map
  * joystick moves with clamping and a dead-man stop
  * publish status changes to listeners (the WebSocket)

If the SDK isn't installed or FIDO_SIMULATE=1, it runs in simulation mode:
commands are logged and acknowledged, which is enough to develop the portal
on a laptop.
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from commands import (
    BY_KEY,
    MCF,
    SPORT_MAP_MODES,
    UNKNOWN,
    SportMaps,
    load_sport_maps,
    parse_motion_switcher_mode,
)

logger = logging.getLogger("fido.robot")

# Topic names (from unitree_webrtc_connect RTC_TOPIC). Duplicated as plain
# strings so simulation mode doesn't need the SDK.
TOPIC_SPORT = "rt/api/sport/request"
TOPIC_MOTION_SWITCHER = "rt/api/motion_switcher/request"
TOPIC_OBSTACLES_AVOID = "rt/api/obstacles_avoid/request"
TOPIC_VUI = "rt/api/vui/request"

MOTION_SWITCHER_CHECK_MODE = 1001
OBSTACLES_AVOID_SWITCH_SET = 1001  # OBSTACLES_AVOID_API["SWITCH_SET"] in 2.3.0


def _env_bool(name: str, default: bool = False) -> bool:
    v = os.environ.get(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass
class RobotSettings:
    # Go2 main board as seen from the Jetson's internal ethernet. Same address
    # whether the house WiFi is up or the dog is in AP mode.
    robot_ip: str = "192.168.123.161"
    # Per-device AES-128 key (32 hex chars). Required by Go2 firmware >= 1.1.15
    # for the local WebRTC handshake. Never commit it; set it in the env file.
    aes_key: Optional[str] = None
    # "auto" (ask the robot), "normal" or "mcf".
    sport_map: str = "auto"
    simulate: bool = False
    # Joystick: max speeds for a full-deflection stick. Conservative for indoors.
    max_vx: float = 0.6     # m/s forward/back
    max_vy: float = 0.4     # m/s strafe
    max_vyaw: float = 1.0   # rad/s turn
    # Dead-man: stop if the portal goes quiet while the stick is held.
    move_timeout: float = 0.5
    request_timeout: float = 5.0

    @classmethod
    def from_env(cls) -> "RobotSettings":
        return cls(
            robot_ip=os.environ.get("FIDO_ROBOT_IP", cls.robot_ip),
            aes_key=os.environ.get("FIDO_AES_KEY") or None,
            sport_map=os.environ.get("FIDO_SPORT_MAP", "auto").strip().lower(),
            simulate=_env_bool("FIDO_SIMULATE"),
            max_vx=_env_float("FIDO_MAX_VX", cls.max_vx),
            max_vy=_env_float("FIDO_MAX_VY", cls.max_vy),
            max_vyaw=_env_float("FIDO_MAX_VYAW", cls.max_vyaw),
            move_timeout=_env_float("FIDO_MOVE_TIMEOUT", cls.move_timeout),
        )


class CommandError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _clamp(v: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


class Robot:
    def __init__(self, settings: RobotSettings):
        self.settings = settings
        normal, mcf, from_sdk = load_sport_maps()
        self.maps = SportMaps(normal, mcf)
        self.sdk_available = from_sdk
        self.sdk_version = self._sdk_version()
        self.simulated = settings.simulate or not from_sdk

        self.state = "simulated" if self.simulated else "idle"
        self.last_error = None  # type: Optional[str]
        self.connected_at = None  # type: Optional[float]

        self.sport_mode = UNKNOWN
        self.sport_mode_source = "pending"
        if settings.sport_map in SPORT_MAP_MODES:
            self.sport_mode = settings.sport_map
            self.sport_mode_source = "env"
        elif self.simulated:
            # Greg's dog is on 1.1.15, which uses MCF ids.
            self.sport_mode = MCF
            self.sport_mode_source = "simulated"

        self._conn = None
        self._tasks = []  # type: List[asyncio.Task]
        self._listeners = []  # type: List[Callable[[dict], None]]
        self._closing = False

        self._moving = False
        self._last_move_at = 0.0
        self._move_in_flight = None  # type: Optional[asyncio.Task]

        if not from_sdk and not settings.simulate:
            logger.warning("unitree_webrtc_connect not importable; running in simulation mode")

    # ── lifecycle ────────────────────────────────────────────────────────────

    async def start(self) -> None:
        loop = asyncio.get_event_loop()
        self._tasks.append(loop.create_task(self._watchdog()))
        if not self.simulated:
            self._tasks.append(loop.create_task(self._supervisor()))
        self._notify()

    async def close(self) -> None:
        self._closing = True
        for t in self._tasks:
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []
        if self._conn is not None:
            try:
                await self._conn.disconnect()
            except Exception:
                pass
            self._conn = None

    # ── status ───────────────────────────────────────────────────────────────

    def add_listener(self, fn: Callable[[dict], None]) -> None:
        self._listeners.append(fn)

    def remove_listener(self, fn: Callable[[dict], None]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

    def status(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "connected": self.is_connected(),
            "simulated": self.simulated,
            "robot_ip": self.settings.robot_ip,
            "sport_mode": self.sport_mode,
            "sport_mode_source": self.sport_mode_source,
            "moving": self._moving,
            "last_error": self.last_error,
            "connected_at": self.connected_at,
            "sdk": {"available": self.sdk_available, "version": self.sdk_version},
        }

    def _notify(self) -> None:
        snap = self.status()
        for fn in list(self._listeners):
            try:
                fn(snap)
            except Exception:
                logger.exception("status listener failed")

    def _set_state(self, state: str, error: Optional[str] = None) -> None:
        changed = state != self.state or error != self.last_error
        self.state = state
        self.last_error = error
        if changed:
            self._notify()

    def is_connected(self) -> bool:
        if self.simulated:
            return True
        if self._conn is None:
            return False
        try:
            ch = self._conn.datachannel.pub_sub.channel
            return ch is not None and ch.readyState == "open"
        except Exception:
            return False

    def ready(self) -> bool:
        return self.simulated or (self.state == "connected" and self.is_connected())

    # ── connection supervisor ────────────────────────────────────────────────

    async def _supervisor(self) -> None:
        backoff = 2.0
        while not self._closing:
            if self._conn is not None and self.is_connected():
                await asyncio.sleep(2.0)
                continue

            if self._conn is not None:
                logger.warning("WebRTC data channel dropped; reconnecting")
                try:
                    await self._conn.disconnect()
                except Exception:
                    pass
                self._conn = None
                self._set_state("disconnected", "connection dropped")
                await asyncio.sleep(1.0)  # let the dog release the old session

            self._set_state("connecting", self.last_error)
            try:
                await self._connect_once()
                backoff = 2.0
                self.connected_at = time.time()
                self._set_state("connected", None)
                await self._detect_sport_mode()
            except asyncio.CancelledError:
                raise
            except Exception as e:  # SDK raises a zoo of exception types
                msg = "{}: {}".format(type(e).__name__, e)
                logger.error("Connect to Go2 at %s failed: %s", self.settings.robot_ip, msg)
                self._conn = None
                self._set_state("disconnected", msg)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30.0)

    async def _connect_once(self) -> None:
        from unitree_webrtc_connect import UnitreeWebRTCConnection, WebRTCConnectionMethod

        logger.info("Connecting to Go2 at %s (LocalSTA)...", self.settings.robot_ip)
        conn = UnitreeWebRTCConnection(
            WebRTCConnectionMethod.LocalSTA,
            ip=self.settings.robot_ip,
            aes_128_key=self.settings.aes_key,
        )
        await asyncio.wait_for(conn.connect(), timeout=30.0)
        self._conn = conn
        logger.info("Connected to Go2")

    async def _detect_sport_mode(self) -> None:
        if self.settings.sport_map in SPORT_MAP_MODES:
            return  # pinned by env; nothing to detect
        mode = UNKNOWN
        try:
            resp = await self._request(TOPIC_MOTION_SWITCHER, MOTION_SWITCHER_CHECK_MODE)
            logger.info("motion_switcher CheckMode reply: %s", resp)
            mode = parse_motion_switcher_mode(resp)
        except Exception as e:
            logger.warning("Could not query motion mode: %s", e)
        self.sport_mode = mode
        self.sport_mode_source = "detected" if mode != UNKNOWN else "undetected"
        if mode == UNKNOWN:
            logger.warning(
                "Sport map undetected: basic commands work, map-specific tricks are "
                "disabled. Set FIDO_SPORT_MAP=mcf (or normal) to enable them."
            )
        self._notify()

    async def redetect_sport_mode(self) -> None:
        if self.simulated:
            return
        saved = self.settings.sport_map
        self.settings.sport_map = "auto"
        try:
            await self._detect_sport_mode()
        finally:
            self.settings.sport_map = saved if saved in SPORT_MAP_MODES else "auto"

    def override_sport_mode(self, mode: str) -> None:
        if mode not in SPORT_MAP_MODES:
            raise CommandError("mode must be one of {}".format(", ".join(SPORT_MAP_MODES)))
        self.sport_mode = mode
        self.sport_mode_source = "override"
        self._notify()

    # ── low-level publish ────────────────────────────────────────────────────

    async def _request(self, topic: str, api_id: int, parameter: Any = None,
                       timeout: Optional[float] = None) -> Any:
        if self.simulated:
            logger.info("[SIM] %s api_id=%s parameter=%s", topic, api_id, parameter)
            return {"simulated": True}
        if not self.is_connected():
            raise CommandError("Robot not connected", status=503)
        options = {"api_id": api_id}  # type: Dict[str, Any]
        if parameter is not None:
            options["parameter"] = parameter if isinstance(parameter, str) else json.dumps(parameter)
        pub_sub = self._conn.datachannel.pub_sub
        return await asyncio.wait_for(
            pub_sub.publish_request_new(topic, options),
            timeout=timeout or self.settings.request_timeout,
        )

    # ── commands ─────────────────────────────────────────────────────────────

    def resolve(self, key: str) -> int:
        if key not in BY_KEY:
            raise CommandError("Unknown command '{}'".format(key), status=404)
        api_id = self.maps.id_for(key, self.sport_mode)
        if api_id is None:
            if self.sport_mode == UNKNOWN:
                raise CommandError(
                    "'{}' differs between normal and MCF firmware and the robot's mode "
                    "isn't known yet. Set FIDO_SPORT_MAP or pick a mode in Settings.".format(key),
                    status=409,
                )
            raise CommandError(
                "'{}' isn't available in {} mode".format(key, self.sport_mode), status=409
            )
        return api_id

    async def command(self, key: str) -> Dict[str, Any]:
        api_id = self.resolve(key)
        if key in ("stop", "damp"):
            self._moving = False
        resp = await self._request(TOPIC_SPORT, api_id)
        logger.info("command %s -> api_id %s (%s)", key, api_id, self.sport_mode)
        return {"ok": True, "command": key, "api_id": api_id, "sport_mode": self.sport_mode,
                "simulated": self.simulated, "response": _jsonable(resp)}

    async def legacy_sport_id(self, normal_id: int) -> Optional[Dict[str, Any]]:
        """Run a hard-coded normal-mode id (choreography / old clients)."""
        api_id = self.maps.translate_legacy_id(normal_id, self.sport_mode)
        if api_id is None:
            logger.warning("Skipping sport id %s: not available in %s mode", normal_id, self.sport_mode)
            return None
        await self._request(TOPIC_SPORT, api_id)
        return {"ok": True, "api_id": api_id}

    async def move(self, x: float, y: float, yaw: float) -> Dict[str, Any]:
        """x/y/yaw are normalized stick values in [-1, 1]."""
        x, y, yaw = _clamp(x), _clamp(y), _clamp(yaw)
        vx = round(x * self.settings.max_vx, 3)
        vy = round(y * self.settings.max_vy, 3)
        vyaw = round(yaw * self.settings.max_vyaw, 3)
        self._last_move_at = time.monotonic()
        idle = abs(vx) < 1e-3 and abs(vy) < 1e-3 and abs(vyaw) < 1e-3

        if idle:
            if self._moving:
                self._moving = False
                await self.command("stop")
                self._notify()
            return {"ok": True, "stopped": True}

        move_id = self.maps.named_id("Move", self.sport_mode) or 1008
        was_moving = self._moving
        self._moving = True
        if not was_moving:
            self._notify()
        # Fire and forget: the stick sends ~10 Hz and we don't want replies to
        # queue up. Skip this tick if the previous one hasn't gone out yet.
        if self._move_in_flight is None or self._move_in_flight.done():
            self._move_in_flight = asyncio.get_event_loop().create_task(
                self._send_move(move_id, vx, vy, vyaw)
            )
        return {"ok": True, "vx": vx, "vy": vy, "vyaw": vyaw}

    async def _send_move(self, move_id: int, vx: float, vy: float, vyaw: float) -> None:
        try:
            await self._request(TOPIC_SPORT, move_id, {"x": vx, "y": vy, "z": vyaw}, timeout=1.0)
        except Exception as e:
            logger.debug("move tick failed: %s", e)

    async def _watchdog(self) -> None:
        """Dead-man stop: if the stick is held but updates stop, stop the dog."""
        while not self._closing:
            await asyncio.sleep(0.1)
            if self._moving and time.monotonic() - self._last_move_at > self.settings.move_timeout:
                logger.warning("No joystick update for %.1fs; stopping", self.settings.move_timeout)
                self._moving = False
                try:
                    await self.command("stop")
                except Exception as e:
                    logger.error("dead-man stop failed: %s", e)
                self._notify()

    # ── settings ─────────────────────────────────────────────────────────────

    async def set_obstacle_avoidance(self, enabled: bool) -> None:
        await self._request(TOPIC_OBSTACLES_AVOID, OBSTACLES_AVOID_SWITCH_SET, {"enable": bool(enabled)})

    async def set_body_height(self, value: float) -> None:
        api_id = self.maps.named_id("BodyHeight", self.sport_mode)
        if api_id is None:
            raise CommandError("Body height isn't available in {} mode".format(self.sport_mode), 409)
        await self._request(TOPIC_SPORT, api_id, {"data": float(value)})

    async def set_led_color(self, color: str) -> None:
        # Carried over from the legacy server; not yet verified on 1.1.15.
        await self._request(TOPIC_VUI, 1003, {"color": color})

    # ── helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _sdk_version() -> Optional[str]:
        try:
            try:
                from importlib.metadata import version  # Python 3.8+
            except ImportError:  # pragma: no cover
                return None
            return version("unitree_webrtc_connect")
        except Exception:
            return None


def _jsonable(v: Any) -> Any:
    try:
        json.dumps(v)
        return v
    except Exception:
        return str(v)
