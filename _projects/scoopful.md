---
layout: project
title: "Scoopful"
date: 2026-10-29
featured: false
weight: 9
description: "A diet tracker for Indian food that you talk to. Say “2 roti, dal tadka, aadha katori sabzi” and it logs each item, with nutrition numbers from a food database and never from the language model."
github: "https://github.com/Yaksh-Patel/scoopful"
demo: ""
paper: ""
status: "Working on-device · v1.3"
ai_assisted: true
role: "Ideation, product decisions, architecture calls, review loop"
built_with: "Claude Code"
platform: "Android 8+ · Kotlin · Jetpack Compose · SQLite · GPT-OSS 120B on Groq, Gemini, and on-device Gemini Nano"
card_result: { value: "95.7%", label: "of 279 test sentences parsed exactly right" }
card_image: /assets/images/projects/scoopful-card-light.jpg
card_image_dark: /assets/images/projects/scoopful-card-dark.jpg
card_image_alt: "Three Scoopful screens with a made-up log: the welcome screen's example, today's calories as a ring, and the month of December."
shots:
  - src: /assets/images/projects/scoopful-screens-light.webp
    dark: /assets/images/projects/scoopful-screens-dark.webp
    width: 1440
    height: 996
    phone: /assets/images/projects/scoopful-screens-phone-light.webp
    phone_dark: /assets/images/projects/scoopful-screens-phone-dark.webp
    phone_width: 720
    phone_height: 1291
    alt: "Screens from Scoopful, with a made-up log. The example on the welcome screen turns “2 roti, dal tadka, aadha katori sabzi” into three items: 2 roti, dal tadka, ½ katori sabzi. The Today screen shows 972 of 2,000 kcal eaten, with protein, carbs and fat. On a wide screen, History also shows December, with a ring for each logged day."
    caption: "Screens from the app. The first is the example on its welcome screen; the log is made up."
  - src: /assets/images/projects/scoopful-trackers-light.webp
    dark: /assets/images/projects/scoopful-trackers-dark.webp
    width: 1440
    height: 800
    phone: /assets/images/projects/scoopful-trackers-phone-light.webp
    phone_dark: /assets/images/projects/scoopful-trackers-phone-dark.webp
    phone_width: 720
    phone_height: 1640
    alt: "Seven tracker styles showing the same day, 972 of 2,000 kcal: Ring, Big number, Bars, Calculator, Rings, Timeline and Plate."
    caption: "The same made-up day in the seven tracker styles you can choose from."
metrics:
  - { value: "95.7%", label: "of 279 test sentences parsed exactly right" }
  - { value: "95.5%", label: "of the 200 rows held out from prompt tuning" }
tags: [Kotlin, Android, Jetpack Compose, LLM, SQLite, AI-Assisted]
---

## The idea

Most calorie trackers make you search a list for every item, and the lists are thin on Indian
home food. Nobody eats "148 g of dal"; they eat a katori of it.

Scoopful takes the sentence you'd actually say, in English or Hinglish, and turns it into a
logged meal. You can also photograph the plate, scan a barcode, or search the food list. What it
understood comes back as chips to confirm, with anything it assumed highlighted, and every item
can be corrected in two taps.

## The model is a translator, not a knowledge base

Ask a language model for the calories in a bowl of rajma and it will answer confidently, right or
wrong. So the one rule in this project is that **no nutrition number ever comes from the model**.

```
"2 roti, dal tadka,
 aadha katori sabzi"
        │
        ▼
Language model
  words → fields: name, amount, unit
  (cloud online, Gemini Nano on the
  phone offline)
        │
        ▼
Food matching
  SQLite: Indian recipe data + USDA,
  plus your own foods
        │
        ▼
Arithmetic
  household measure → grams
  → nutrients
        │
        ▼
Chips to confirm
        │
        ▼
The day's log
```

A figure the database doesn't have shows as "–", not as a guess. The same goes for a nutrition
label read from a photo: a number the app isn't sure of is left empty for you to fill in.

## Measuring the parser

Prompts are compared on a fixed set of 279 test sentences, scored item by item. The score is for the
parser alone: the food's name, the amount, the unit, and whether you stated the amount or it was
assumed. It says nothing about food matching or the nutrition numbers. 200 of the 279 rows are held
out, and no prompt is tuned on them. They are not fully unseen, though: the app's fixed rules, such as
default units, were written with all the rows in view.

The current prompt, running on GPT-OSS 120B, served by Groq, gets **95.7%** of the full set exactly
right (267 of 279) and **95.5%** of the held-out rows (191 of 200). A prompt is never edited in place: a
change becomes a new version, compared with the old one on the same rows.

## What else it does

- **Next meal.** Suggests something you've eaten before and not for the longest time. It reads
  your history only; no model is involved.
- **Goals and history.** Calories, protein, carbs, fat, fibre and cholesterol by day, week, month
  or year. Averages say how many incomplete days they left out.
- **Foods to watch.** Optional tags for diabetes, high blood pressure or high cholesterol, set by
  fixed thresholds and the food database.
- **Around the app.** A home-screen widget, Health Connect, meal reminders, backup and CSV export.

## What I actually contributed

The code is AI-written. Some of the calls that shaped it:

- **Rotating between free models.** Each free tier has a daily limit, and one model alone would
  hit it. I asked for a rotation: every meal goes to the next model with quota left, and one that
  runs out rests. Paid models are there but stay off unless you turn them on.
- **Reviewing the answer key by hand.** Food matching is scored against a list of which food each
  phrase should mean. I checked that list myself, because a wrong key would have made a bad
  matcher look good.
- **No red.** Going over a target isn't an error, so nothing in the app turns red, not even an
  invalid field. A tracker that scolds you is one you stop opening.

Setup steps are in [Build and run](https://github.com/Yaksh-Patel/scoopful/blob/main/docs/build.md), and the full feature list is in
[Features](https://github.com/Yaksh-Patel/scoopful/blob/main/docs/features.md).
