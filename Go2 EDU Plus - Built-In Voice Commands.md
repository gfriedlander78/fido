# Unitree Go2 EDU Plus: Built-In Voice Commands

The Go2 EDU Plus has a built-in voice module with an assistant called **BenBen**. You can speak commands directly to the robot without any app or phone connection. The robot listens, responds verbally, and executes the action.

> **Note:** Offline voice recognition on the Go2 natively supports Chinese. For English voice commands, use the Unitree Go app's BenBen Dog feature with your phone's system language set to English. The Go app also has a complete "Go2 Voice Phrase" section with the full canonical list of supported phrases.

---

## Greeting & Wake

| You Say | Robot Response | Action |
|---------|---------------|--------|
| "Hello" | "I'm here" | Acknowledges and awaits command |

## Tricks & Actions

| You Say | Robot Response | Action |
|---------|---------------|--------|
| "Dance" / "Let's dance" | "OK, let's dance!" / "As you wish" | Performs a wiggle/dance routine |
| "Wish you good luck" | — | Stands up and bows |
| "Stretch" | — | Full body stretch (front legs forward, rear up) |
| "Jump" | — | Leaps forward |
| "Say hello" / "Hello" (context-dependent) | — | Waves a front paw |
| "Shake hand" | — | Extends a paw |
| "Heart" / "Finger heart" | — | Makes a heart gesture with front legs |

### SDK-Mapped Tricks (available via voice or app)

These are the preset trick names in the firmware. Many can be triggered by voice through BenBen, though the exact spoken phrase may differ from the internal name:

| Internal Name | What It Does |
|---------------|-------------|
| `hello` | Waves a front paw |
| `stretch` | Stretches out |
| `sit` | Sits down |
| `rise_sit` | Rises from sitting |
| `wallow` | Rolls on the ground |
| `scrape` | Scrapes/paws at the ground |
| `front_flip` | Front flip |
| `front_jump` | Leaps forward |
| `front_pounce` | Pounces forward |
| `back_flip` | Backflip |
| `finger_heart` | Heart gesture |
| `dance1` | Dance routine 1 |
| `dance2` | Dance routine 2 |
| `dance3` | Dance routine 3 |
| `dance4` | Dance routine 4 |

## Posture & Basic Movement

| You Say | Robot Response | Action |
|---------|---------------|--------|
| "Stand up" | — | Stands from sitting or lying down |
| "Sit down" / "Sit" | — | Sits |
| "Lay down" / "Lie down" | — | Lies flat (damping mode) |

The voice assistant also supports directional movement with specific distances and angles:

| You Say | Action |
|---------|--------|
| "Go forward [X] meters" | Walks forward the specified distance |
| "Go backward [X] meters" | Walks backward |
| "Turn left [X] degrees" | Rotates left |
| "Turn right [X] degrees" | Rotates right |

## Mode Switching

| You Say | Robot Response | Action |
|---------|---------------|--------|
| "I'm climbing now" | — | Activates stair climbing mode |
| "I'm the Flash" | — | Activates run mode |
| "Start obstacle avoidance" | — | Activates obstacle avoidance |

## Lock & Unlock

| You Say | Robot Response | Action |
|---------|---------------|--------|
| "Yes, sir" | "It's done" | Stops all movement, locks the robot |
| "OK, now I can move" | — | Unlocks the robot for movement |

## System Commands

| You Say | Action |
|---------|--------|
| "Volume up" / "Volume down" | Adjusts speaker volume |
| "Take a photo" | Captures a photo from the front camera |
| "Play music" | Plays built-in music |

---

## Where to Find the Complete List

The above is compiled from official Unitree user manuals and SDK documentation. Unitree maintains the full, up-to-date list of voice phrases inside the **Unitree Go app** under **Go2 Voice Phrase**. If a command you expect isn't working, check there first; the exact phrasing sometimes matters.

## Sources

- [Unitree Go2 User Manual (PDF)](https://static.generation-robots.com/media/Go2-User-Manual.pdf)
- [Unitree Go2 Developer Docs](https://support.unitree.com/home/en/developer)
- [Go2 CLI / Robot Documentation](https://unitree-go2-robot.github.io/humble/go2cli/index.html)
- [RoboVerse Go2 App Console Commands](https://wiki.theroboverse.com/en/unitree-go2-app-console-commands)
