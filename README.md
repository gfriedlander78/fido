# Friedlander Robot Dog Project

Unitree Go2 EDU Plus deployment covering three use cases, all part of one unified project.

## Project Structure

```
├── office-companion/    # Office morale & knowledge bot (AAE, Durham NC)
├── home-companion/      # Family companion behaviors (clutter, checklists, pantry)
├── home-automation/     # Hearth + Alexa + screen gating integration
└── docs/
    ├── planning/        # Vision docs, playbooks, roadmaps, scripts
    ├── reference/       # SDK docs, getting started guides
    └── manuals/         # Official Unitree Go2 manuals (PDF)
```

## Use Cases

**Office Companion** — Slack-integrated morale bot at All American Entertainment. 16 behavioral scripts, calendar reminders, traffic/weather, wellness walks.

**Home Companion** — Family robot for the Friedlander household. Clutter enforcement, checklist accountability, pantry monitoring, fun interactions.

**Home Automation** — Integration layer connecting Hearth Display, Alexa, tablet lockdown (ScreenTreat/Qustodio), and the robot dog. Screen time gated behind checklists.

## Tech Stack
- Python-first
- OpenAI API (GPT-4) for personality and agent logic
- Jetson Orin NX 16GB onboard (Ubuntu 20.04, ROS 2 Foxy)
- Slack bot for remote control
- Voice as primary interface

## Status
Work in progress. Not for production deployment yet.
