# Deploy the FastAPI daemon + portal to the Jetson

Run these **on the Jetson** (SSH in as `unitree`, house WiFi IP 192.168.2.207).
The Jetson has internet over the house WiFi and the repo is public, so it pulls
code straight from GitHub. No password goes in any script or file.

Target: JetPack 5.1.1, Ubuntu 20.04, Python 3.8.10. Result: the `fido-web`
service runs the new daemon on port **8080**.

> Expected until the AES key exists: the daemon starts, the portal loads, and the
> status pill says **Dog offline** with an `AesKeyRequiredError` (or similar) under
> Settings → Last error. That's correct. Firmware 1.1.15 won't accept a WebRTC
> session without the key. Everything else can be verified now.

## 0. One-time: passwordless SSH and service restarts

From the laptop (this asks for the Jetson password once, then never again):

```bash
ssh-keygen -t ed25519            # skip if ~/.ssh/id_ed25519 already exists
ssh-copy-id unitree@192.168.2.207
ssh unitree@192.168.2.207 'echo key auth OK'
```

On the Jetson, let `unitree` restart only this service without a sudo password
(asks for the sudo password this one time):

```bash
echo 'unitree ALL=(root) NOPASSWD: /bin/systemctl start fido-web, /bin/systemctl stop fido-web, /bin/systemctl restart fido-web, /bin/systemctl status fido-web' \
  | sudo tee /etc/sudoers.d/fido-web && sudo chmod 440 /etc/sudoers.d/fido-web && sudo visudo -cf /etc/sudoers.d/fido-web
```

Steps 1–7 below still use plain `sudo` for apt and installing the unit file;
after this they only prompt if sudo's cache has expired.

## 1. Stop the old service and back up ~/fido

```bash
sudo systemctl stop fido-web
STAMP=$(date +%Y%m%d-%H%M)
mv ~/fido ~/fido-backup-$STAMP
sudo cp /etc/systemd/system/fido-web.service ~/fido-backup-$STAMP/fido-web.service.old 2>/dev/null || true
echo "backup: ~/fido-backup-$STAMP"
```

Rollback at any point: `sudo systemctl stop fido-web; rm -rf ~/fido; mv ~/fido-backup-$STAMP ~/fido; sudo cp ~/fido/fido-web.service.old /etc/systemd/system/fido-web.service; sudo systemctl daemon-reload; sudo systemctl start fido-web`.

## 2. Get the new code

```bash
git clone https://github.com/gfriedlander78/fido ~/fido
cd ~/fido && git log --oneline -1
mkdir -p ~/fido/media
cp -a ~/fido-backup-$STAMP/media/. ~/fido/media/ 2>/dev/null || true   # keep any songs
```

## 3. System packages

```bash
sudo apt-get update
sudo apt-get install -y python3-venv python3-dev portaudio19-dev ffmpeg avahi-daemon
```

`portaudio19-dev` is needed because the SDK's `pyaudio` dependency compiles from
source on aarch64.

## 4. Python 3.8 venv + dependencies (SDK 2.0.5 → 2.3.0)

A fresh venv, so nothing from the old 2.0.5 install leaks in:

```bash
cd ~/fido
python3 -m venv venv
. venv/bin/activate
pip install --upgrade "pip<25" wheel
pip install -r home-companion/requirements.txt
python -c "from importlib.metadata import version as v; print('sdk', v('unitree_webrtc_connect'), 'fastapi', v('fastapi'))"
python -c "from unitree_webrtc_connect import SPORT_CMD_MCF; print('MCF BackFlip =', SPORT_CMD_MCF['BackFlip'])"
```

Expect `sdk 2.3.0` and `MCF BackFlip = 2043`. If an install fails on aarch64,
stop here and report the error; the old service can be restored with the
rollback line above.

## 5. Build the portal

Needs Node 18+. Ubuntu 20.04's own nodejs is too old, so use NodeSource:

```bash
node -v 2>/dev/null || { curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - && sudo apt-get install -y nodejs; }
cd ~/fido/home-companion/portal && npm ci && npm run build
ls dist/index.html
```

If this step is skipped or fails, the daemon still runs and redirects `/` to the
old PWA at `/legacy/`.

## 6. Config: ~/fido/fido.env

```bash
cp ~/fido/home-companion/deploy/fido.env.example ~/fido/fido.env
chmod 600 ~/fido/fido.env
```

Leave `FIDO_AES_KEY=` empty for now (placeholder). When the key is available,
put the 32-hex-char value there and restart the service. The file is outside
git; never commit it. Optional: set `FIDO_SPORT_MAP=mcf` to skip auto-detection
on 1.1.15.

## 7. Install the unit and start it

```bash
sudo cp ~/fido/home-companion/deploy/fido-web.service /etc/systemd/system/fido-web.service
sudo systemctl daemon-reload
sudo systemctl enable fido-web
sudo systemctl restart fido-web
sleep 3; systemctl --no-pager status fido-web | head -15
```

## 8. Verify

```bash
curl -s localhost:8080/api/status; echo
curl -s localhost:8080/api/commands | head -c 300; echo
curl -s -o /dev/null -w "portal %{http_code}\n" localhost:8080/
journalctl -u fido-web -n 40 --no-pager
```

Expected right now: HTTP 200s, `"simulated": false`, `"state": "disconnected"`
or `"connecting"`, and `last_error` mentioning the AES key. Then open
**http://192.168.2.207:8080** on the iPad.

## 9. fido.local (optional, now)

```bash
sudo hostnamectl set-hostname fido
sudo systemctl restart avahi-daemon
```

Then **http://fido.local:8080**. Port 80 is held by another process on the
Jetson (`sudo ss -ltnp 'sport = :80'` shows which). Once it's freed, set
`FIDO_PORT=80` in `fido.env` and restart; the unit already allows binding 80.

## Later updates

```bash
cd ~/fido && git pull && . venv/bin/activate && pip install -r home-companion/requirements.txt \
  && (cd home-companion/portal && npm ci && npm run build) && sudo systemctl restart fido-web
```
