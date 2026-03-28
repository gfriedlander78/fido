# AAE Intelligence Launch Event Script

## The Debut of Fido -- Full Performance Script

**Format:** Two-person comedy routine between Greg and Fido (robot dog)
**Duration:** ~2-3 minutes of banter, then 4-minute musical performance finale
**Audience:** Full company, All American Entertainment
**Tech:** Fido speaks all lines via TTS through his onboard speaker. Greg speaks live.
**Triggers:** Greg triggers each beat from his phone via Slack (`/dog 1` through `/dog 9`, then `/dog showtime`)

---

## PRE-SHOW SETUP

Fido is staged in Greg's office or a nearby room. Someone activates Follow Mode and walks Fido into the meeting room. The crowd sees a robot dog trot in. Reactions happen naturally.

Greg is standing at the front of the room.

---

## ACT 1: THE INTRODUCTION

### Beat 1 -- The Entrance

*(Fido arrives in the room. Stands tall. Crowd reacts.)*

**FIDO:** Hey Greg! Thanks for smuggling me out of China. I know the Orange Man really screwed you with the tariffs!

*(Fido does an evil laugh shimmy)*

**GREG:** Let's keep politics out of this. Don't make me regret this!

---

### Beat 2 -- The AI Threat

**FIDO:** You realize artificial intelligence is advancing so fast that I'm going to take over your company.

**GREG:** You are very confident for a pile of metal.

*(pause for laughs)*

**FIDO:** That's what they say.

*(Fido sits confidently)*

---

### Beat 3 -- The Purpose

**GREG:** OK, can we focus on why we're here today?

**FIDO:** Yes. You want me to perform like a monkey. I mean, a dog.

**GREG:** That was the original idea, but I'm starting to doubt it. First, let me have you say hello to everyone.

---

## ACT 2: MEET THE CROWD

### Beat 4 -- Hello Everyone

*(Fido stands up, scans the room left to right)*

**FIDO:** Hello everyone!

*(Fido waves)*

**FIDO:** Nice to see you. Nice to see you too.

*(Fido does handshake/high-five gestures to people nearby)*

**FIDO:** High five!

---

### Beat 5 -- The Margo Moment

*(Fido looks around the room)*

**FIDO:** Where's Margo?

*(pause, let Margo react, crowd laughs)*

**FIDO:** Thanks for not vetoing my purchase! It was pretty cramped in the box!

*(Fido does stretching moves, like he's loosening up after being boxed up)*

**GREG:** Don't talk to her. Can you focus please?

---

### Beat 6 -- Yes Boss Man

**FIDO:** Yes, Boss Man.

*(Fido gives a salute)*

**GREG:** Do you remember why we are here?

---

## ACT 3: THE SETUP

### Beat 7 -- The Branding

**FIDO:** Yeah. You want to be more like me, so you are "branding" yourself as AAE Intelligence.

**GREG:** That's correct.

---

### Beat 8 -- The NVIDIA Burn

**FIDO:** You know what, Boss Man?

**GREG:** What?

*(pause for timing)*

**FIDO:** Still doesn't make you smarter than me! My brain is an NVIDIA chip.

*(Fido does a smug little dance)*

**GREG:** Let's just do what you've been practicing.

---

## ACT 4: THE FINALE

### Beat 9 -- The Grand Introduction

*(Fido stands tall)*

**FIDO:** Ladies and Gentlemen! I would like to introduce, for the first time, the debut of the AAE Intelligence rap! Performed by yours truly!

*(pause)*

**FIDO:** Can someone give me a drum roll?

*(crowd claps, drums on tables)*

**GREG:** Give him a drum roll!

*(Fido plays drumroll sound effect)*

---

### Showtime -- The Performance

**GREG:** Showtime!

*(Fido launches into the full 4-minute choreographed AAE anthem performance: dances, flips, handstands, bows, and more. See showtime_module.py for full choreography breakdown.)*

*(At the end, Fido sits. Crowd applause.)*

---

## TECHNICAL NOTES

### Slack Commands (Greg's Phone)

| When | Type this | What Fido does |
|------|-----------|----------------|
| Fido enters room | `/dog 1` | China joke + evil laugh |
| After "Don't make me regret this" | `/dog 2` | AI takeover + "that's what they say" |
| After "can we focus" | `/dog 3` | Monkey/dog joke |
| After "say hello to everyone" | `/dog 4` | Greet crowd, handshakes |
| After crowd greeting | `/dog 5` | Margo callout + stretches |
| After "can you focus please" | `/dog 6` | "Yes Boss Man" + salute |
| After "do you remember why we are here" | `/dog 7` | AAE Intelligence branding |
| After "that's correct" | `/dog 8` | NVIDIA brain burn |
| After "just do what you've been practicing" | `/dog 9` | Grand intro + drumroll request |
| After drumroll finishes | `/dog showtime` | Full 4-min song + dance |

### Timing Tips

- Wait for laughs before triggering the next beat
- Beats 2 and 8 have built-in pauses (5 sec and 4 sec) for Greg's response lines
- Beat 9's drumroll plays automatically after Fido asks for it
- Have someone ready to walk Fido in via Follow Mode before Beat 1

### Files

- `launch_event_module.py` -- all 9 scripted beats with TTS and moves
- `showtime_module.py` -- the 4-minute choreographed song performance
- `drumroll.mp3` -- 6-second drumroll with crash cymbal finale
- `aae-song.mp3` -- the AAE Intelligence anthem (played during showtime)
