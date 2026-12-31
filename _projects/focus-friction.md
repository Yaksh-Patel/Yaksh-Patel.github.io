---
layout: project
title: "FocusFriction"
date: 2026-07-27
featured: false
weight: 10
description: "An Android notes app that puts a deliberate speed bump in front of your distracting apps. Open one and you see your own notes and a small challenge first."
github: "https://github.com/Yaksh-Patel/FocusFriction"
demo: ""
paper: ""
status: "Working on-device"
ai_assisted: true
role: "Ideation, product decisions, architecture calls, review loop"
built_with: "Claude Code, Codex"
platform: "Android · Expo SDK 57 · React Native 0.86 · Kotlin native modules · SQLite"
card_image: /assets/images/projects/focus-card-light.jpg
card_image_dark: /assets/images/projects/focus-card-dark.jpg
card_image_alt: "Three FocusFriction screens with sample notes: the notes home, the pause screen with a sum to solve, and today's counts."
shots:
  - src: /assets/images/projects/focus-screens-light.webp
    dark: /assets/images/projects/focus-screens-dark.webp
    width: 1440
    height: 950
    phone: /assets/images/projects/focus-screens-phone.webp
    phone_width: 624
    phone_height: 905
    alt: "The pause screen over an app called Scoopful, with four note headings and the sum 35 − 10 to solve. On a wide screen there are two more: the notes home, with coloured notes and checklists, and the Focus tab, with today's count of 4 paused, 2 continued, 1 skipped and 1 backed out."
    caption: "The app being paused here is Scoopful, my food log. The notes and counts are samples."
tags: [React Native, Expo, Kotlin, Android, AI-Assisted]
---

## The idea

App blockers fail because blocking is binary: either you can't open the app, or you disable the
blocker and open it freely. FocusFriction adds *friction* instead of a wall. You can always get
through, but it costs a few seconds of real effort, which is usually enough to notice you didn't
mean to open the app at all.

The pause screen shows **your own note headings**, the things you wrote down that you meant to be
doing. One tap opens that note instead of the feed. That only works if the notes are worth having
on their own, so notes are the home screen and pausing is a mode. Everything works with it off.

## What it does

- **Notes.** Text notes and checklists with colours, labels, pinning, an archive and search. The
  editor saves as you type.
- **Pausing.** Pick the apps to pause, and optionally the hours. Opening one brings up a
  challenge: arithmetic, tapping a phrase's words in order, or one ten-second breath.
- **A cost that grows.** The arithmetic gets harder with each app's opens that day: easy for the
  first three, medium for the next two, hard from the sixth.
- **Unlocks.** Solving it gives you 10 minutes and skipping gives you 3. Both can be changed.

## How interception works

The whole decision, and the screen that follows it, is **native**. No JavaScript runs when an app
is paused.

```
Monitored app opened (e.g. YouTube)
        │
        ▼
FocusAccessibilityService          TYPE_WINDOW_STATE_CHANGED
        │
        ▼
FocusPolicyRepository.shouldIntercept(packageId)
        ├── is pausing enabled?
        ├── is this package monitored?
        ├── are we inside the active schedule window?
        └── is this package already unlocked?
        │
        ▼  (yes)
PauseActivity (native)             note headings + the challenge
        ├── Continue   → solved: unlock, launch the app
        ├── Skip       → shorter unlock, launch the app
        ├── Open note  → no unlock, opens that note
        └── Back       → no unlock, home screen
```

The accessibility service needs a **synchronous** answer the instant a window changes, so the
policy, the challenges and the outcome log all live in Kotlin. React Native draws the notes and
settings, copies note headings into the native store, and collects the pause events the next time
the app is opened.

## Two designs that failed first

- **Launching the React Native app to show the pause.** It had to start up while the native side
  was already clearing the session. It lost that race often enough that pausing seemed not to work.
- **A system overlay window.** It was fast, but it sat above the status bar, the navigation
  buttons and the lock screen, so it trapped you inside it. An ordinary native screen turned out
  to be the right answer: quick to appear, and the phone still behaves like a phone.

## What I actually contributed

The code is AI-written. The decisions weren't. Three that changed the outcome:

- **Keeping the decision native.** The first version asked JavaScript whether to intercept. It
  worked in testing and fell apart in practice. Recognising *why* it was flaky, and that the fix
  was architectural rather than a tuning problem, was the single most valuable call I made on
  this project.
- **Deriving daily metrics instead of storing them.** The model's first pass kept mutable daily
  counters, and they drifted out of sync with reality within a day. I had them replaced with an
  append-only event log that computes counts on read.
- **The excluded-packages guard.** Nothing stopped a bad policy from intercepting the launcher or
  Settings and locking you out of the phone. I asked what happens if the user monitors their own
  launcher; the hardcoded exclusion list came out of that question.

That's the pattern I keep seeing: the AI writes competent code quickly, and the leverage
sits in knowing which competent-looking thing is going to fail in the real world.

## Structure

```
src/core/          notesStore · appStore · settingsStore
                   sessionManager · nativeBridge · appStorage
src/screens/       NotesScreen · NoteEditor · FocusScreen · SettingsScreen
src/theme/         Material 3 tokens, light/dark, dynamic colour

android/…/focusfriction/
                   FocusAccessibilityService · FocusPolicyRepository
                   PauseActivity · FrictionEngine
                   FocusBridgeModule · InstalledAppsModule
```

Android-only by design: the interception model has no iOS equivalent.

The full walkthrough is in [How interception works](https://github.com/Yaksh-Patel/FocusFriction/blob/main/docs/how-it-works.md),
and the setup steps are in [Build and run](https://github.com/Yaksh-Patel/FocusFriction/blob/main/docs/build.md).
