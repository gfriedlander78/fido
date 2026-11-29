import time

import pytest
from fastapi.testclient import TestClient

import web_server


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("FIDO_SIMULATE", "1")
    monkeypatch.setenv("FIDO_SPORT_MAP", "mcf")
    with TestClient(web_server.app) as c:
        yield c


def test_status(client):
    s = client.get("/api/status").json()
    assert s["simulated"] is True
    assert s["connected"] is True
    assert s["sport_mode"] == "mcf"
    assert s["voice"]["implemented"] is False


def test_command_resolves_mcf_id(client):
    r = client.post("/api/command/back_flip").json()
    assert r["ok"] and r["api_id"] == 2043
    assert client.post("/api/command/sit").json()["api_id"] == 1009


def test_unavailable_and_unknown_commands(client):
    assert client.post("/api/command/wiggle").status_code == 409
    assert client.post("/api/command/nope").status_code == 404


def test_catalog_marks_availability(client):
    cmds = {c["key"]: c for c in client.get("/api/commands").json()["commands"]}
    assert cmds["sit"]["available"] and not cmds["wiggle"]["available"]
    assert cmds["back_flip"]["caution"]


def test_sport_map_override(client):
    client.post("/api/sport-map", json={"mode": "normal"})
    assert client.post("/api/command/back_flip").json()["api_id"] == 1044
    assert client.post("/api/sport-map", json={"mode": "bogus"}).status_code == 400


def test_legacy_trick_endpoint_translates(client):
    assert client.post("/api/trick", json={"sport_id": 1301}).json()["api_id"] == 2044


def test_move_clamps_and_deadman_stops(client):
    r = client.post("/api/move", json={"x": 1.0, "y": 0, "yaw": -1.0}).json()
    assert r["vx"] == 0.6 and r["vyaw"] == -1.0
    assert client.get("/api/status").json()["moving"] is True
    time.sleep(0.9)  # > FIDO_MOVE_TIMEOUT
    assert client.get("/api/status").json()["moving"] is False
    assert client.post("/api/move", json={"x": 2.0}).status_code == 422


def test_websocket_status_and_move(client):
    with client.websocket_connect("/ws") as ws:
        first = ws.receive_json()
        assert first["type"] == "status"
        ws.send_json({"type": "ping", "t": 1})
        msgs = [ws.receive_json() for _ in range(1)]
        assert any(m["type"] == "pong" for m in msgs)
        ws.send_json({"type": "move", "x": 0.5, "y": 0, "yaw": 0})
        m = ws.receive_json()
        assert m["type"] == "status" and m["status"]["moving"] is True


def test_ptt_placeholder(client):
    r = client.post("/api/voice/ptt", json={"state": "start"}).json()
    assert r["implemented"] is False and r["ptt"] == "listening"


def test_routines_listed(client):
    assert "ymca" in client.get("/api/routines").json()["routines"]


def test_sound_rejects_unknown_file(client):
    assert client.post("/api/sound", json={"file": "../../etc/passwd"}).status_code == 404
