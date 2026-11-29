# Home Companion: Fido control daemon + iPad portal

Runs on the Go2's Jetson Orin NX. One process (`web_server.py`, FastAPI) holds
the WebRTC link to the dog and serves the React portal to the iPad.

```
iPad (Safari, landscape) ──HTTP + WebSocket──▶ web_server.py (Jetson, :8080)
                                                   │ robot.py: one WebRTC session
                                                   ▼
                                          Go2 main board 192.168.123.161
```

| File | What it does |
|---|---|
| `web_server.py` | FastAPI app: REST + `/ws`, serves `portal/dist` |
| `robot.py` | WebRTC connect/reconnect, sport-map detection, commands, joystick dead-man |
| `commands.py` | Command catalog and normal vs MCF id resolution (no deps, unit-tested) |
| `choreography.py`, `media_player.py` | YMCA / Yakko's World routines, local playback |
| `portal/` | React + Vite SPA, iPad Pro landscape first |
| `static/` | Old vanilla PWA, still served at `/legacy` until the portal fully replaces it |
| `deploy/` | systemd unit and env template |

## Normal vs MCF command ids

`unitree_webrtc_connect` 2.3.0 ships two id maps. Firmware 1.1.7+ (this dog is
on 1.1.15) uses `SPORT_CMD_MCF`, where a few tricks have different ids
(BackFlip 1044→2043, Handstand 1301→2044, CrossStep 1302→2051) and some don't
exist (WiggleHips, MoonWalk, Bound, OnesidedStep). The portal only ever sends
command keys like `sit` or `back_flip`; `robot.py` resolves the id against the
active map.

`FIDO_SPORT_MAP=auto` (default) asks the dog via the motion-switcher CheckMode
request after connecting. If the reply isn't recognized, the mode is `unknown`:
commands with the same id in both maps (sit, stand, hello, dance, stop...) still
work, and the map-specific tricks are greyed out until you pick a mode in
Settings or set `FIDO_SPORT_MAP=mcf`. Nothing guesses.

## Develop on a laptop (no dog)

```bash
cd home-companion
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
FIDO_SIMULATE=1 python web_server.py         # http://localhost:8080
python -m pytest tests                        # 18 tests, Python 3.8+

cd portal && npm install
npm run dev        # hot-reload UI on :5173, proxies /api and /ws to :8080
npm run build      # writes portal/dist, which web_server.py serves
```

## Deploy to the Jetson

**Step-by-step (backup, Python 3.8 venv, SDK 2.0.5 → 2.3.0, fido.env, service
restart, rollback): see [DEPLOY.md](DEPLOY.md).** Summary:

Node isn't needed on the Jetson: build `portal/dist` on the laptop and copy it
over with the Python files (`deploy_to_jetson.sh` does both).

```bash
# on the laptop, repo root
JETSON_IP=192.168.2.207 ./deploy_to_jetson.sh

# on the Jetson, once
sudo apt-get install -y portaudio19-dev python3-dev ffmpeg   # for the SDK's pyaudio
cp ~/fido/home-companion/deploy/fido.env.example ~/fido/fido.env && nano ~/fido/fido.env
sudo cp ~/fido/home-companion/deploy/fido-web.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl restart fido-web
journalctl -u fido-web -f
```

Close the Unitree phone app first: the dog accepts one WebRTC client at a time.

### fido.local

`fido.local` comes from avahi advertising the Jetson's hostname, so the
simplest route is `sudo hostnamectl set-hostname fido` (check
`systemctl status avahi-daemon`). Until port 80 is sorted, the portal is at
**http://fido.local:8080**. Something else already holds port 80 on the Jetson;
once we know what it is and can free it, set `FIDO_PORT=80` in `fido.env` (the
unit already grants the bind capability) and the URL becomes `http://fido.local`.

The daemon talks to the dog over the Jetson's internal ethernet
(192.168.123.161), so the daemon-to-dog link doesn't depend on the house WiFi.
How the iPad reaches the Jetson when the house WiFi is down (dog AP mode) is the
offline-fallback work and is not solved in this PR.

## API

See the docstring at the top of `web_server.py`, or `http://<jetson>:8080/docs`
for the generated OpenAPI page. Joystick values are normalized (-1..1) and
scaled by `FIDO_MAX_VX/VY/VYAW`; if the portal stops sending while the stick is
held (WiFi blip, tab closed), the daemon sends StopMove after
`FIDO_MOVE_TIMEOUT` (0.5 s).
