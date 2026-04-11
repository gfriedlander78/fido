# Quick Start - Fido Voice Bot

## 5-Minute Setup (First Time)

### 1. Get OpenAI API Key
Go to https://platform.openai.com/api-keys and copy your key (starts with `sk-`)

### 2. Create .env File
```bash
cd /path/to/robot\ dog/home-companion/
cat > .env << 'EOF'
OPENAI_API_KEY=sk-your-key-here
GO2_IP=192.168.123.161
DOG_NAME=Fido
DEBUG_MODE=false
EOF
```

### 3. Run Setup Script
```bash
chmod +x setup_voice.sh
./setup_voice.sh
# Takes 5-10 minutes, installs everything needed
```

### 4. Start the Bot
```bash
python3 voice_bot.py
```

**That's it!** The bot is now listening for "Fido" or "Hey Fido".

---

## Basic Commands

Say these to your Go2:

| Command | Example |
|---------|---------|
| **Time** | "Fido, what time is it?" |
| **Joke** | "Fido, tell me a joke" |
| **Greeting** | "Hey Fido, hello!" |
| **Sit** | "Fido, sit" |
| **Dance** | "Fido, do a dance" |
| **Backflip** | "Fido, do a backflip" |
| **Chat** | "Fido, how are you today?" |

---

## Handy Commands

### Stop the Bot
Press `Ctrl+C`

### Run with Debug Output
```bash
DEBUG_MODE=true python3 voice_bot.py
```

### Run in Background
```bash
# Start in background
nohup python3 voice_bot.py > voice.log 2>&1 &

# View logs
tail -f voice.log

# Stop it
pkill -f voice_bot.py
```

### Test Configuration
```bash
python3 voice_config.py
```

### Test Command Routing
```bash
python3 << 'EOF'
import asyncio
from voice_commands import CommandRouter

async def test():
    router = CommandRouter()
    response, _ = await router.route_command("tell me a joke")
    print(response)

asyncio.run(test())
EOF
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "ModuleNotFoundError: go2_webrtc_driver" | Run: `pip install -e /tmp/go2_webrtc_connect[audio]` |
| "WebRTC connection failed" | Check: `ping 192.168.123.161` and verify Go2 is powered on |
| "OPENAI_API_KEY not set" | Create .env file with key (see #2 above) |
| "No audio recorded" | Enable microphone in Go2 app, speak louder |
| "API timeout" | Check internet: `ping google.com` |

---

## File Locations

```
/path/to/robot dog/home-companion/
├── voice_bot.py          ← Start here: python3 voice_bot.py
├── voice_config.py       ← Configure settings
├── voice_module.py       ← Audio handling (don't edit)
├── voice_commands.py     ← Command routing (don't edit)
├── requirements_voice.txt
├── setup_voice.sh        ← Run once: ./setup_voice.sh
├── .env                  ← Your API key goes here
├── QUICK_START.md        ← This file
├── INTEGRATION_GUIDE.md  ← Detailed guide
└── IMPLEMENTATION_SUMMARY.md ← Technical details
```

---

## What Happens Inside

1. **You speak**: "Hey Fido, tell me a joke"
2. **Go2 records**: Captures audio from built-in mic (48kHz stereo)
3. **Jetson receives**: WebRTC stream to voice_module.py
4. **Whisper transcribes**: "hey fido tell me a joke"
5. **Wake word detected**: "hey fido" found, extract "tell me a joke"
6. **Command routing**: voice_commands.py → joke handler
7. **Generate response**: Pick random joke
8. **TTS creates audio**: OpenAI converts joke to speech (MP3)
9. **Upload to Go2**: Send MP3 via AudioHub
10. **Play on speaker**: Go2's speaker plays the joke
11. **Back to listening**: Loop back to step 1

---

## Network Info

- **Jetson IP**: 192.168.123.18 (check with `ifconfig`)
- **Go2 IP**: 192.168.123.161 (default, adjust in .env if needed)
- **Connection**: Both on same WiFi network (2.4GHz or 5GHz)
- **Test connection**: `ping 192.168.123.161`

---

## If Something Breaks

1. **Check the logs**:
   ```bash
   DEBUG_MODE=true python3 voice_bot.py
   ```

2. **Verify API key**:
   ```bash
   cat .env | grep OPENAI_API_KEY
   ```

3. **Test Go2 connection**:
   ```bash
   ping 192.168.123.161
   ```

4. **Check internet**:
   ```bash
   ping google.com
   ```

5. **Verify Go2 is on**:
   - Check Go2 app on your phone
   - Check if Go2 lights are on
   - Try unplugging and plugging back in

---

## Performance Tips

**Faster responses:**
- Use built-in commands (jokes, time, tricks) - no GPT-4 needed
- Speak clearly and not too fast
- Use shorter commands

**Save API costs:**
- Use built-in commands instead of asking general questions
- Disable personality responses if you don't need them

**Lower latency:**
- Faster internet = faster API calls
- Closer to WiFi router
- Don't use other bandwidth-heavy apps

---

## Support Files

- **INTEGRATION_GUIDE.md** - Detailed setup and troubleshooting
- **IMPLEMENTATION_SUMMARY.md** - Technical architecture
- **voice_config.py** - All settings to customize

---

## Next Level

Once basic voice bot works:
1. Add custom commands (edit voice_commands.py)
2. Implement sport command execution
3. Add Slack integration
4. Connect to smart home (lights, thermostat, etc.)

See INTEGRATION_GUIDE.md for advanced setup!

---

**Happy voice commanding! 🎤🤖**
