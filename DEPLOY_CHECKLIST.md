# Fido Deploy Checklist

Everything you need to go from "files on my laptop" to "PWA running on the robot."

## Step 1: Sync to Git (WSL2 terminal)

```bash
cd ~/office-dog-bot
git checkout dev/wip

# Option A: Use the sync script
cp "/mnt/c/Users/Greg/Documents/Claude/Projects/robot dog/sync_to_git.sh" .
chmod +x sync_to_git.sh
./sync_to_git.sh

# Option B: Manual rsync + commit
rsync -av --delete \
  --exclude='.git/' --exclude='__pycache__/' --exclude='venv/' \
  --exclude='dogbot/' --exclude='~$*' --exclude='*.pyc' \
  "/mnt/c/Users/Greg/Documents/Claude/Projects/robot dog/" .
git add -A
git status
git commit -m "Home companion PWA + backend wiring"
git push origin dev/wip
```

## Step 2: Connect Ethernet

1. Power on the Go2 (wait for it to stand up)
2. Plug ethernet from laptop into the Go2's ethernet port
3. Open **admin PowerShell** and set your IP:
   ```
   netsh interface ip set address "Ethernet" static 192.168.123.100 255.255.255.0
   ```
4. Test the connection:
   ```
   ssh unitree@192.168.123.18
   ```
   Password: `123`

## Step 3: Deploy to Jetson (WSL2 terminal)

```bash
cd ~/office-dog-bot
chmod +x deploy_to_jetson.sh
./deploy_to_jetson.sh
```

This rsyncs everything to `/home/unitree/fido/` on the Jetson, creates the venv, and installs pip dependencies.

For subsequent deploys after code-only changes:
```bash
./deploy_to_jetson.sh --quick
```

## Step 4: Install Go2 WebRTC SDK (first time only)

SSH into the Jetson and install the SDK if it's not already there:

```bash
ssh unitree@192.168.123.18
# password: 123

cd /home/unitree
git clone https://github.com/legion1581/go2_webrtc_connect.git
cd go2_webrtc_connect
source /home/unitree/fido/venv/bin/activate
pip install -e .
```

If the Jetson needs internet for this, enable sharing on your laptop:
- Windows: Network Connections > right-click Wi-Fi > Properties > Sharing > share to Ethernet
- On Jetson: `sudo route add default gw 192.168.123.100`
- On Jetson: `echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf`
- (May need to re-run the netsh IP command after enabling sharing)

## Step 5: Start the PWA Server

```bash
ssh unitree@192.168.123.18
cd /home/unitree/fido
source venv/bin/activate
cd home-companion
python web_server.py
```

You should see:
```
[INFO] Connected to Go2 via WebRTC
[INFO] Serving Fido PWA on http://0.0.0.0:8080
```

## Step 6: Connect from Phones/Tablets

Open Safari on any iPhone/iPad connected to home WiFi and go to:

```
http://192.168.123.18:8080
```

**Important:** The Jetson is on the Go2's internal ethernet network (192.168.123.x), not your home WiFi. For phones to reach it, you need one of:

- **Option A (easiest for now):** Connect your laptop to both WiFi and ethernet. The laptop bridges the networks. Phones hit the laptop's WiFi IP and you add a port forward.
- **Option B (best long-term):** Install a USB WiFi dongle on the Jetson so it joins your home WiFi directly. DroneBlocks has an installer: https://github.com/DroneBlocks/go2-wifi-adapter
- **Option C (quick test):** Just use the laptop browser at `http://192.168.123.18:8080` to verify everything works.

## Quick Test (no phones needed)

From your laptop browser:
```
http://192.168.123.18:8080
```

Pick a profile, try a trick, test the joystick. If you see toasts like "Trick sent!" and the dog responds, you're golden.
