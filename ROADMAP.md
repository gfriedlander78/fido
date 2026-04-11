# Project Fido - Feature Roadmap

**Platform:** Unitree Go2 EDU Plus with Jetson Orin NX 16GB
**Owner:** Greg Friedlander, All American Entertainment
**Repo:** [gfriedlander78/fido](https://github.com/gfriedlander78/fido)
**Last Updated:** April 11, 2026

---

## Phase 1: Voice Foundation

| Feature | Description | Effort | Priority | Status |
|---------|-------------|--------|----------|--------|
| WebRTC Voice Pipeline | Mic capture, VAD, Whisper transcription, TTS playback through Go2 speaker | Done | High | :white_check_mark: Done |
| Wake Word Detection | Listen for "Fido" or "Hey Fido" before processing commands | Done | High | :white_check_mark: Done |
| Sport Command Execution | Wire voice commands to physical tricks (sit, dance, flip, etc.) via WebRTC data channel | Small | High | :construction: In Progress |
| GPT-4 Conversational Fallback | When no built-in command matches, GPT-4 responds in Fido's personality | Done | High | :white_check_mark: Done |
| Local MP3 Playback | Store MP3s on the Jetson and play through the Go2 speaker on voice command. No internet required. Foundation for all choreographed dance routines (YMCA, Hamilton, etc.). | Small | High | :black_circle: Not Started |

---

## Phase 2: Smarter Voice + AI Agent

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| OpenAI Realtime API | Replace Whisper+TTS with streaming voice API for much lower latency, more natural conversations | Medium | High | :black_circle: Not Started | [WSO2](#references) |
| LLM Tool-Calling for Tricks | Let GPT-4 decide which trick to perform based on conversation context instead of keyword matching (e.g. "show off" triggers random dance) | Medium | High | :black_circle: Not Started | [MCP](#references) |
| MCP Server Integration | Use Model Context Protocol so Claude or GPT can control Fido through natural language with full context awareness | Medium | Medium | :purple_circle: Research | [MCP](#references) |
| Conversation Memory | Remember who Fido is talking to and previous interactions across sessions | Medium | Medium | :black_circle: Not Started | |
| Multi-Language Voice | "Fido, speak Spanish" switches all speech output to the requested language. Stays in that language until told to switch back. Supports Spanish, French, German, Japanese, etc. via TTS language parameter + system prompt swap. | Small | High | :black_circle: Not Started | |

---

## Phase 3: Camera + Vision

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| "Take a Picture" Command | Capture photo from Go2 front camera on voice command, save/share it. Great for AAE launch event photo booth mode. | Medium | High | :black_circle: Not Started | [WSO2](#references) |
| "What Do You See?" Command | Send camera frame to GPT-4 Vision and describe the scene through the speaker | Medium | Medium | :black_circle: Not Started | |
| Person Detection + Following | Use YOLO or built-in tracking to follow a specific person around the room | Large | Medium | :black_circle: Not Started | |
| Face Recognition | Recognize family members and greet them by name | Large | Low | :black_circle: Not Started | |

---

## Phase 4: Autonomous Navigation

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| Room Mapping (SLAM) | Build a 3D map of the house/office using Go2's LiDAR. CMU autonomy stack uses only built-in sensors. | Large | Medium | :black_circle: Not Started | [CMU](#references) |
| Go-To-Room Commands | "Fido, go to the kitchen" using mapped locations | Large | Medium | :black_circle: Not Started | |
| Patrol Mode | Scheduled or on-demand walkthrough of the house/office with obstacle avoidance | Large | Low | :black_circle: Not Started | [CMU](#references) |
| Come When Called | "Fido, come here!" triggers navigation to the sound source | Large | Medium | :black_circle: Not Started | |

---

## Phase 5: Home + Family Companion

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| ADHD Reminders | Fido walks to you and delivers time-based or location-based reminders (take meds, start homework, leave for school) | Medium | High | :black_circle: Not Started | |
| Morning/Evening Routines | Choreographed sequences: wake-up announcements, bedtime countdown, chore reminders for the girls | Medium | High | :black_circle: Not Started | |
| Hamilton Surprise for Hannah | Secret "hamilton" command triggers choreographed dance to the Hamilton opening number | Small | High | :construction: In Progress | |
| YMCA Dance Routine | "Fido, play YMCA" triggers Village People's YMCA from local MP3 with choreographed sport commands timed to the music (dance moves, waves, jumps synced to the beat). Full crowd-pleaser routine. | Medium | High | :black_circle: Not Started | |
| Yakko's World for Ari | "Fido, Yakko's World!" plays the Animaniacs song from local MP3 with a choreographed dance routine. Ends with a random fun country/flag fact for Ari. | Medium | High | :black_circle: Not Started | |
| Geography Buddy Mode | "Fido, tell me about Brazil" shares a kid-friendly country fact + flag description. "Fido, quiz me" runs a flags/countries trivia game with trick reactions (backflip for correct, lie-down for wrong + encouragement). Built for Ari's love of flags and countries. | Medium | Medium | :black_circle: Not Started | |
| Smart Home Integration | Connect Fido to smart home devices (lights, thermostat, locks) so he can report status or trigger actions | Large | Low | :black_circle: Not Started | |

---

## Phase 6: Office Morale Bot

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| Slack Command Interface | Control Fido remotely via Slack (/dog sit, /dog dance, /dog patrol) | Medium | High | :black_circle: Not Started | |
| Office Patrol + Greetings | Fido roams the office on schedule, greets people, does tricks on request | Large | Medium | :black_circle: Not Started | |
| AAE Launch Event Mode | Photo booth, scripted performance, crowd interaction for the Intelligence launch event | Medium | High | :black_circle: Not Started | [WSO2](#references) |
| Meeting Timer / Standup Bot | Fido announces standup time, keeps time, does a trick when standup is done | Small | Low | :black_circle: Not Started | |

---

## Phase 7: Advanced (Long-term)

| Feature | Description | Effort | Priority | Status | Ref |
|---------|-------------|--------|----------|--------|-----|
| Custom RL Gaits | Train custom movement behaviors in Isaac Sim simulation, deploy to real robot | Very Large | Low | :black_circle: Not Started | [RL](#references) |
| Multi-Dog Coordination | If you get a second Go2, choreographed dual performances | Very Large | Low | :black_circle: Not Started | |
| Emotional State Engine | Fido expresses mood through body language, LED colors, and voice tone based on interactions | Large | Low | :black_circle: Not Started | |

---

## References

| Key | Project | Link |
|-----|---------|------|
| WSO2 | AI Agent with Go2 (OpenAI Realtime API + photo booth) | [Blog Post](https://wso2.com/library/blogs/how-we-gave-life-to-an-ai-agent-with-unitree-go2-robot/) |
| MCP | Go2 MCP Server (natural language robot control) | [GitHub](https://github.com/lpigeon/unitree-go2-mcp-server) |
| CMU | Autonomy Stack (SLAM + navigation, built-in sensors only) | [GitHub](https://github.com/jizhang-cmu/autonomy_stack_go2) |
| RL | Unitree RL Gym + Isaac Lab | [GitHub](https://github.com/unitreerobotics/unitree_rl_gym) |

### Other Useful Resources

- [Go2 Voice + OpenAI Tutorial](https://hackmd.io/@c12hQ00ySVi6JYIERU7bCg/ByAOr12qJg)
- [unitree_webrtc_connect (Python)](https://pypi.org/project/unitree-webrtc-connect/)
- [Unofficial Go2 Python SDK](https://github.com/legion1581/go2_python_sdk)
- [Go2 ROS2 SDK](https://github.com/abizovnuralem/go2_ros2_sdk)
- [Awesome Unitree Robots](https://github.com/shaoxiang/awesome-unitree-robots)
- [Unitree Developer Docs](https://support.unitree.com/home/en/developer)
- [DroneBlocks Go2 Course](https://learn.droneblocks.io/p/getting-started-with-unitree-go2)
