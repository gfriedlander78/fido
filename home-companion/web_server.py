"""
Fido control daemon (FastAPI).

Replaces the old stdlib http.server version of this file. Same job, same
port, same systemd unit (`fido-web` runs `python web_server.py`): serve the
portal and drive the dog. The robot logic lives in robot.py, the command
catalog and normal/MCF id resolution in commands.py.

Run:
    python web_server.py                  # 0.0.0.0:8080
    FIDO_PORT=9000 python web_server.py
    FIDO_SIMULATE=1 python web_server.py  # no robot needed

Config (env vars, or an env file passed to systemd; never commit secrets):
    FIDO_PORT          default 8080
    FIDO_HOST          default 0.0.0.0
    FIDO_ROBOT_IP      default 192.168.123.161 (Go2 main board from the Jetson)
    FIDO_AES_KEY       per-device key, needed on firmware >= 1.1.15
    FIDO_SPORT_MAP     auto | normal | mcf   (default auto)
    FIDO_SIMULATE      1 to run without the robot
    FIDO_MEDIA_DIR     sound/music folder (default ../media)
    FIDO_MAX_VX / FIDO_MAX_VY / FIDO_MAX_VYAW / FIDO_MOVE_TIMEOUT  joystick limits

Endpoints:
    GET  /api/status            connection + sport-map status
    GET  /api/commands          command catalog, with availability for the current map
    POST /api/command/{key}     run a command: stand, sit, down, hello, stop, dance1...
    POST /api/stop              stop moving and cancel any routine
    POST /api/move              {"x": 0..1, "y": .., "yaw": ..} normalized stick values
    GET  /api/routines          choreographed routines
    POST /api/routine           {"name": "ymca"}
    GET  /api/sounds            files in the media dir
    POST /api/sound             {"file": "drumroll.mp3"}
    POST /api/setting           {"key": "volume"|"obstacle_avoidance"|"body_height"|"led_color", "value": ...}
    POST /api/sport-map         {"mode": "normal"|"mcf"|"auto"}
    POST /api/voice/ptt         {"state": "start"|"stop"}  placeholder until the voice loop lands
    POST /api/trick             {"sport_id": 1016}  legacy raw normal-mode ids, translated
    WS   /ws                    status push; also accepts {"type":"move",...} and {"type":"ping"}
"""

import asyncio
import json
import logging
import os
import subprocess
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, List, Optional, Set

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from commands import GROUP_LABELS
from robot import CommandError, Robot, RobotSettings

HERE = Path(__file__).resolve().parent
PORTAL_DIST = Path(os.environ.get("FIDO_PORTAL_DIR", HERE / "portal" / "dist"))
LEGACY_STATIC = HERE / "static"
MEDIA_DIR = Path(os.environ.get("FIDO_MEDIA_DIR", HERE.parent / "media"))
SOUND_EXTS = {".mp3", ".m4a", ".wav", ".ogg", ".flac"}

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("fido.web")


# ── Routines (choreography.py) ───────────────────────────────────────────────

class Routines:
    """Wraps the legacy ChoreographyEngine so it runs on our event loop."""

    def __init__(self, robot: Robot):
        self.robot = robot
        self.current = None  # type: Optional[str]
        self._task = None  # type: Optional[asyncio.Task]
        self.engine = None
        self.media = None
        try:
            from choreography import ChoreographyEngine
            from media_player import MediaPlayer

            self.media = MediaPlayer(None, media_dir=str(MEDIA_DIR))
            self.engine = ChoreographyEngine(
                sport_command_fn=self._sport,
                speak_fn=self._speak,
                media_player=self.media,
            )
        except Exception as e:
            logger.warning("Choreography unavailable: %s", e)

    async def _sport(self, normal_id: int) -> None:
        await self.robot.legacy_sport_id(normal_id)

    async def _speak(self, text: str) -> None:
        # Local TTS (Piper) arrives with the voice loop. For now, log it.
        logger.info("[speak] %s", text)

    def names(self) -> List[str]:
        if self.engine is None:
            return []
        from choreography import get_routine_names
        return get_routine_names()

    def start(self, name: str) -> None:
        if self.engine is None:
            raise CommandError("Choreography engine not available", 503)
        if name not in self.names():
            raise CommandError("Unknown routine '{}'".format(name), 404)
        if self._task is not None and not self._task.done():
            raise CommandError("Already performing {}".format(self.current), 409)
        self.current = name
        self._task = asyncio.get_event_loop().create_task(self._run(name))

    async def _run(self, name: str) -> None:
        try:
            result = await self.engine.perform(name)
            logger.info("Routine %s finished: %s", name, result)
        finally:
            self.current = None

    async def cancel(self) -> None:
        if self.engine is not None and self.engine.is_performing:
            self.engine.cancel()
        if self._task is not None and not self._task.done():
            self._task.cancel()
        self.current = None


# ── Status broadcast ─────────────────────────────────────────────────────────

class Hub:
    """Fans status snapshots out to connected WebSocket clients."""

    def __init__(self):
        self.queues = set()  # type: Set[asyncio.Queue]

    def publish(self, snap: dict) -> None:
        for q in list(self.queues):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            q.put_nowait(snap)


def full_status(app: FastAPI) -> dict:
    robot = app.state.robot  # type: Robot
    snap = robot.status()
    snap["routine"] = app.state.routines.current
    snap["voice"] = {"ptt": app.state.ptt, "implemented": False}
    snap["server_time"] = time.time()
    return snap


# ── App ──────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    robot = Robot(RobotSettings.from_env())
    app.state.robot = robot
    app.state.routines = Routines(robot)
    app.state.hub = Hub()
    app.state.ptt = "idle"
    robot.add_listener(lambda _snap: app.state.hub.publish(full_status(app)))
    await robot.start()
    logger.info("Fido daemon up (simulated=%s, sport_mode=%s)", robot.simulated, robot.sport_mode)
    try:
        yield
    finally:
        await app.state.routines.cancel()
        await robot.close()


app = FastAPI(title="Fido", version="0.2.0", lifespan=lifespan)


@app.exception_handler(CommandError)
async def _command_error(_request: Request, exc: CommandError):
    return JSONResponse({"ok": False, "error": str(exc)}, status_code=exc.status)


class MoveBody(BaseModel):
    x: float = Field(0.0, ge=-1.0, le=1.0, description="forward(+)/back(-), normalized")
    y: float = Field(0.0, ge=-1.0, le=1.0, description="left(+)/right(-), normalized")
    yaw: float = Field(0.0, ge=-1.0, le=1.0, description="turn left(+)/right(-), normalized")


class RoutineBody(BaseModel):
    name: str


class SoundBody(BaseModel):
    file: str


class SettingBody(BaseModel):
    key: str
    value: Any = None


class SportMapBody(BaseModel):
    mode: str


class PttBody(BaseModel):
    state: str


class TrickBody(BaseModel):
    sport_id: int


@app.get("/api/status")
async def get_status():
    return full_status(app)


@app.get("/api/commands")
async def get_commands():
    robot = app.state.robot  # type: Robot
    return {
        "sport_mode": robot.sport_mode,
        "groups": [{"key": k, "label": v} for k, v in GROUP_LABELS.items()],
        "commands": robot.maps.catalog(robot.sport_mode),
    }


@app.post("/api/command/{key}")
async def post_command(key: str):
    if key == "stop":
        await app.state.routines.cancel()
    return await app.state.robot.command(key)


@app.post("/api/stop")
async def post_stop():
    await app.state.routines.cancel()
    return await app.state.robot.command("stop")


@app.post("/api/move")
async def post_move(body: MoveBody):
    return await app.state.robot.move(body.x, body.y, body.yaw)


@app.post("/api/trick")
async def post_trick(body: TrickBody):
    """Legacy endpoint: raw normal-mode sport id, translated to the active map."""
    result = await app.state.robot.legacy_sport_id(body.sport_id)
    if result is None:
        raise CommandError("sport_id {} not available in {} mode".format(
            body.sport_id, app.state.robot.sport_mode), 409)
    return result


@app.get("/api/routines")
async def get_routines():
    return {"routines": app.state.routines.names(), "current": app.state.routines.current}


@app.post("/api/routine")
async def post_routine(body: RoutineBody):
    app.state.routines.start(body.name)
    app.state.hub.publish(full_status(app))
    return {"ok": True, "routine": body.name}


def _list_sounds() -> List[str]:
    if not MEDIA_DIR.is_dir():
        return []
    return sorted(p.name for p in MEDIA_DIR.iterdir() if p.suffix.lower() in SOUND_EXTS)


@app.get("/api/sounds")
async def get_sounds():
    return {"sounds": _list_sounds()}


@app.post("/api/sound")
async def post_sound(body: SoundBody):
    if body.file not in _list_sounds():  # also blocks path traversal
        raise HTTPException(404, "Sound not found: {}".format(body.file))
    media = app.state.routines.media
    if media is None:
        raise CommandError("Media player not available", 503)
    asyncio.get_event_loop().create_task(media.play(body.file, method="local"))
    return {"ok": True, "file": body.file}


@app.post("/api/setting")
async def post_setting(body: SettingBody):
    robot = app.state.robot  # type: Robot
    key, value = body.key, body.value
    if key == "volume":
        vol = max(0, min(100, int(value)))
        try:
            subprocess.run(["amixer", "sset", "Master", "{}%".format(vol)],
                           capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError) as e:
            raise CommandError("Volume failed: {}".format(e), 500)
        return {"ok": True, "key": key, "value": vol}
    if key == "obstacle_avoidance":
        await robot.set_obstacle_avoidance(bool(value))
    elif key == "body_height":
        await robot.set_body_height(float(value))
    elif key == "led_color":
        await robot.set_led_color(str(value))
    else:
        raise CommandError("Unknown setting: {}".format(key))
    return {"ok": True, "key": key, "value": value}


@app.post("/api/sport-map")
async def post_sport_map(body: SportMapBody):
    robot = app.state.robot  # type: Robot
    if body.mode == "auto":
        await robot.redetect_sport_mode()
    else:
        robot.override_sport_mode(body.mode)
    return {"ok": True, "sport_mode": robot.sport_mode, "source": robot.sport_mode_source}


@app.post("/api/voice/ptt")
async def post_ptt(body: PttBody):
    if body.state not in ("start", "stop"):
        raise CommandError("state must be start or stop")
    app.state.ptt = "listening" if body.state == "start" else "idle"
    logger.info("[voice] push-to-talk %s (voice loop not built yet)", body.state)
    app.state.hub.publish(full_status(app))
    return {"ok": True, "implemented": False, "ptt": app.state.ptt}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    hub = app.state.hub  # type: Hub
    queue = asyncio.Queue(maxsize=8)  # type: asyncio.Queue
    hub.queues.add(queue)
    await websocket.send_json({"type": "status", "status": full_status(app)})

    async def sender():
        while True:
            try:
                snap = await asyncio.wait_for(queue.get(), timeout=5.0)
            except asyncio.TimeoutError:
                snap = full_status(app)  # heartbeat so the portal can spot a dead link
            await websocket.send_json({"type": "status", "status": snap})

    send_task = asyncio.get_event_loop().create_task(sender())
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            kind = msg.get("type")
            if kind == "move":
                try:
                    await app.state.robot.move(float(msg.get("x", 0)), float(msg.get("y", 0)),
                                               float(msg.get("yaw", 0)))
                except CommandError as e:
                    await websocket.send_json({"type": "error", "error": str(e)})
            elif kind == "ping":
                await websocket.send_json({"type": "pong", "t": msg.get("t")})
    except WebSocketDisconnect:
        pass
    finally:
        send_task.cancel()
        hub.queues.discard(queue)
        # Whoever was driving just vanished: the dead-man timer will stop the dog.


# ── Static: React portal (built), legacy PWA kept at /legacy for now ─────────

if LEGACY_STATIC.is_dir():
    app.mount("/legacy", StaticFiles(directory=str(LEGACY_STATIC), html=True), name="legacy")

if PORTAL_DIST.is_dir() and (PORTAL_DIST / "index.html").is_file():
    if (PORTAL_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=str(PORTAL_DIST / "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        candidate = (PORTAL_DIST / path).resolve()
        if path and candidate.is_file() and PORTAL_DIST.resolve() in candidate.parents:
            return FileResponse(str(candidate))
        return FileResponse(str(PORTAL_DIST / "index.html"))
else:
    @app.get("/", include_in_schema=False)
    async def no_portal():
        logger.warning("Portal not built (%s missing); serving legacy PWA", PORTAL_DIST)
        return RedirectResponse("/legacy/")


def main() -> None:
    import uvicorn

    host = os.environ.get("FIDO_HOST", "0.0.0.0")
    port = int(os.environ.get("FIDO_PORT", "8080"))
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
