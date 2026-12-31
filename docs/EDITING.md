# Editing the site

[Back to the README](../README.md)

## Where to edit what

| I want to change… | Edit |
|---|---|
| Name, role, tagline, socials, nav | `_config.yml` → `author`, `nav_pages` |
| Hero headline, blurb, credential row, readout card labels | `_config.yml` → `hero` (`credentials`, `blurb` / `blurb_more`, `instrument`) |
| The hero's drift-chart readout (illustrative SVG) | `_includes/hero-instrument.html` |
| "What I work on" strip and its evidence links | `_config.yml` → `focus_areas` (`link_label`, `link_url`) |
| Which projects show on home, and their order | `featured` / `weight` in `_projects/*.md` front matter |
| Years of experience in the hero | `_config.yml` → `career` (counts from the start date, steps every 6 months) |
| Homepage sections and order | `index.md` |
| Bio, timeline, toolkit chips | `about/index.md` |
| Colors, type, spacing | `assets/css/main.scss` (design tokens at the top) |
| Writing topics (the sections under Writing) | `_config.yml` → `topics` + a stub in `blog/topics/` |
| Theme toggle, reveal, writing filters | `assets/js/main.js` |

Colours, type and spacing have their own page: [design tokens](DESIGN.md).

## Adding content

### A blog post — `_posts/YYYY-MM-DD-title.md`

```yaml
---
title: "Post title"
date: 2026-08-26
categories: [statistics]      # topic slugs — these place the post in a section
tags: [experimentation, power]
read_time: 8                  # optional
excerpt: "One sentence for the card and the search index."
---
```

`layout` and `narrow` come from `_config.yml` defaults; don't set them per post.

**`categories` is the routing field.** Each entry must match a `slug` under
`topics:` in `_config.yml`, because that is what files the post into a section,
lights up its filter chip, and turns the pill on its card into a link. More than
one is fine — a post listing `[statistics, philosophy]` shows up under both. A
category that is not a known topic still renders as a plain grey pill, but it
gets no section and no filter.

### A project — `_projects/name.md`

```yaml
---
title: "Project name"
date: 2026-07-27
description: "One sentence for the card."
github: "https://github.com/..."
demo: ""            # empty is fine — blank fields are hidden
paper: ""
status: "Working on-device"
platform: "Android · Kotlin"                 # renders as "Stack"
role: "Ideation, architecture, review loop"  # renders as "My role"
built_with: "Claude Code, Codex"
ai_assisted: true   # routes the card into the AI Lab section + adds the badge
tags: [Kotlin, Android]
---
```

`ai_assisted: true` is the only switch that matters for placement: the Work page splits
projects into **Applied ML** and **AI Lab** on that flag, and the flag also adds the
`AI-built` badge and the attribution note on the project page.

> Empty strings are **truthy** in Liquid, and `!= blank` does not help — Jekyll has no
> ActiveSupport, so neither `nil` nor `""` responds to `blank?`. The templates normalise
> every optional field with `| default: "" | strip` and compare against `""`. Follow that
> pattern when adding fields, or you get buttons linking nowhere.

### More keys for a project page

All of these are optional. A page never shows an empty space for one that is missing.

| Key | What it does |
|---|---|
| `metrics` | Up to three results as tiles on the project page: a list of `{ value, label }` |
| `metrics_note` | One line under the tiles, for a caveat about the numbers |
| `card_metrics: true` | Shows the same tiles on the Work card, when the card has no picture |
| `card_result` | One result, `{ value, label }`, on the Work card |
| `card_image`, `card_image_dark`, `card_image_alt` | The Work card's picture, 800 x 500, in `assets/images/projects/` |
| `shots` | Pictures on the project page. The fields are listed at the top of `_includes/project-shots.html` |
| `writeup_url`, `writeup_label` | A button to the post or series about the project |
| `ai_note` | Replaces the standard line about AI-written code. Also works on a project without `ai_assisted` |
| `featured`, `weight` | `featured` gives the project a full card on the home page; `weight` sets the order (lowest first) |
