---
layout: project
title: "Nothing Widgets"
date: 2026-05-04
featured: false
weight: 11
description: "Seven minimal Android home-screen widgets: clock, battery, torch, steps, ringer, speed and timer. Dark, dot-matrix, deliberately sparse, and sized to whatever slot you drop them into."
github: "https://github.com/Yaksh-Patel/Nothings-Widget"
demo: ""
paper: ""
status: "In daily use"
ai_assisted: true
role: "Ideation, product decisions, architecture calls, review loop"
built_with: "Claude Code, Codex"
platform: "Android 12+ · Kotlin · RemoteViews · no libraries"
card_image: /assets/images/projects/nothing-card.jpg
card_image_alt: "Two of the widgets on a black background: a dot-matrix clock, and live network speed."
shots:
  - src: /assets/images/projects/nothing-home-light.webp
    dark: /assets/images/projects/nothing-home-dark.webp
    width: 1080
    height: 1745
    half: true
    alt: "An Android home screen with all seven widgets on a black background: a dot-matrix clock, network speed at 2.4 MB down and 316 KB up per second, a battery at 82%, 6,842 of 10,000 steps (a sample value), a timer at 24:58, the torch on, and the ringer set to ring."
    caption: "All seven, on an emulator. It has no step sensor, so the step count is a sample value."
  - src: /assets/images/projects/nothing-faces-light.webp
    dark: /assets/images/projects/nothing-faces-dark.webp
    width: 1280
    height: 1580
    half: true
    alt: "All fourteen clock faces showing 4:19: System, Split-flap, Calculator, Dot matrix, Pixel, LED, Funky, Bubble, Mono, Orbit, Day arc, Glyph, Stack and Words."
    caption: "The fourteen clock faces."
metrics:
  - { value: "7", label: "widgets, from 1×1 up to 4×2" }
  - { value: "0", label: "libraries, not even androidx" }
  - { value: "0.3 MB", label: "release APK (about), fonts included" }
tags: [Kotlin, Android, RemoteViews, Widgets, AI-Assisted]
---

## The idea

I wanted the Nothing Phone's widget aesthetic — dark, dot-matrix, almost aggressively
sparse — on surfaces I'd actually use every day.

An independent project, not made or endorsed by Nothing Technology.

| Widget | What it does |
|---|---|
| **Clock** | Time and date in one of fourteen faces, from split-flap to a dotted orbit to the time in words. |
| **Battery** | Charge drawn as a battery cell. Turns red only when it's genuinely low. |
| **Torch** | One-tap flashlight that fills in when lit. |
| **Steps** | A dot-matrix walker on a dotted trail, standing where today's count has reached against your goal. |
| **Ringer** | One-tap cycle through ring / vibrate / silent, drawn as a live orb. Red on silent. |
| **Speed** | Live download and upload rate, with totals since boot. |
| **Timer** | A countdown with presets and quick add-a-minute buttons. |

Each one ships layouts from 1×1 up to 4×2, and the launcher picks the right one for the slot. One
theme repaints them all: dark, light or matched to the wallpaper, with adjustable opacity and an
accent colour. The warning red is separate from the accent, so picking green can't paint a nearly
dead battery green.

## How it's built

Deliberately plain Android. No Compose, no Glance, no DI framework, and **no dependencies at
all**, not even `androidx`. Classic `RemoteViews`, with the visuals drawn onto bitmaps at render
time by a small canvas layer. The release APK is about 0.3 MB, fonts included.

```
widget/
├── BaseNothingWidgetProvider     shared AppWidgetProvider behaviour
├── *WidgetProvider               one per widget
├── WidgetRenderCoordinator       the catalog; decides what needs redrawing
├── WidgetPresence                tracks which widgets are actually pinned
├── SensorServiceController       starts/stops the one service on demand
├── MinuteTicker                  one minute alarm; never wakes the phone
├── ThemeWatch                    repaints when the resolved palette changes
└── renderers/                    one renderer per widget, plus the clock faces

service/WidgetSensorService       runs for speed, a lit torch, live sync
util/                             StepReader · TimerController · …
```

## What it costs when nobody is looking

Most of the engineering went into battery:

- **Steps need no service.** The phone's step counter is a hardware total, so nothing has to stay
  alive for a step to count. The app reads it once a minute while the screen is on.
- **The timer costs nothing while it runs.** The launcher draws the countdown itself, and one
  alarm marks the end.
- **Speed stops with the screen.** It samples once a second, and pauses when the screen is off.

## What I actually contributed

The code is AI-written. The calls that make it not-a-toy came out of review, not out of the
first draft:

- **The foreground service only runs when it has to.** The initial version kept a sensor
  service alive permanently — a constant battery tax for widgets the user might not even
  have added. I pushed for `WidgetPresence`: track what's actually pinned, and if nothing on the
  home screen needs the service, stop it entirely.
- **Redrawing only when something changed.** Sensor ticks arrive far faster than the display
  meaningfully changes, and the first pass allocated a fresh bitmap on every one of them.
  Bitmaps are now cached on what actually changes a pixel, so a tick that moves nothing is free.
- **Cutting widgets that worked.** Weather, calendar, data usage, storage and Do Not Disturb were
  all built, and I had them removed. The app lost its location, calendar and internet permissions
  with them, which is a better feature than any of the five.

None of these is a clever algorithm. They're the kind of thing you only catch if you know what
a widget does to a phone's battery when nobody's watching — which is exactly the gap
between *code that compiles* and *code you'd keep installed*.

- **minSdk** 31 (Android 12) · **targetSdk** 36 · JDK 17 · Kotlin

Build steps and the full architecture notes are in
[Build and project structure](https://github.com/Yaksh-Patel/Nothings-Widget/blob/main/docs/build.md).
