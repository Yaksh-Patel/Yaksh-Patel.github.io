# Editing the site

[Back to the README](../README.md)

Find what you want to change, edit that file, then [publish](#publish-a-change). Most of the words on
the home page are in one file, `_config.yml`.

## Every page

| I want to change… | Edit |
|---|---|
| Name, role, location, email, GitHub and LinkedIn links | `_config.yml` → `author` |
| The line about me under every post and project | `_config.yml` → `author` → `bio` |
| My photo | `avatar-352.jpg`, `avatar-704.jpg` and `avatar.jpg` in `assets/images/`, keeping the names and sizes |
| The menu at the top and bottom | `_config.yml` → `nav_pages` |
| The title and description in search results | `_config.yml` → `title`, `tagline`, `description` |
| The picture shown when someone shares a link | `assets/images/og.png` |
| Colours, type, spacing | `assets/css/main.scss`, tokens at the top. See [Design tokens](DESIGN.md) |
| How things behave: theme switch, search, full-screen sketches | `assets/js/main.js` |

## Home

| I want to change… | Edit |
|---|---|
| Big headline and the text under it | `_config.yml` → `hero` → `headline_lead`, `headline_accent`, `blurb`, `blurb_more` |
| The Now / Before / Education row | `_config.yml` → `hero` → `credentials` |
| Years of experience | `_config.yml` → `career`. It counts from the start date and steps up every 6 months |
| Words on the small chart card | `_config.yml` → `hero` → `instrument`. The chart itself is `_includes/hero-instrument.html` |
| Which projects show, and their order | `featured` and `weight` at the top of each file in `_projects/` |
| "What I work on" and its links | `_config.yml` → `focus_areas` |
| The Writing part | Nothing: it shows the newest three by itself |
| The contact box at the bottom, or the order of the parts | `index.md` |

## About

All of it is in `about/index.md`, under these headings: Experience, Education, Approach, Toolkit and
Contact. To add a job, copy a whole `<div class="timeline-item">` block and change the words.

## Work

| I want to change… | Edit |
|---|---|
| A project's card or page | Its file in `_projects/` |
| The intro, or the AI Lab note | `projects/index.html`. The intro says how many applied projects there are |
| Add a project | [Add a project](#add-a-project) below |

## Writing

| I want to… | Go to |
|---|---|
| Add, change or remove a post | [Add a post](ADD-A-POST.md) |
| Change the intro | `blog/index.html` |
| Add or rename a topic | [Adding a topic](WRITING.md#adding-a-topic) |
| Change a series, its questions or its flow chart | [A multi-part series](WRITING.md#a-multi-part-series) |
| Draw or redraw a sketch | [Hand-drawn diagrams](WRITING.md#hand-drawn-diagrams) |

## Resources

| I want to change… | Edit |
|---|---|
| The counts and small facts for the three Atlas sites | `_config.yml` → `resources`. About uses the ML Atlas count too |
| The words | `resources/index.html` |
| The screenshots | `assets/images/resources/`, one light and one dark for each, 800 x 500 |
| The counts for the two series | Nothing: they are counted from the posts and questions |

## Two small pages

- **Publications** is `publications/index.md`. Nothing is listed yet, so it isn't in the menu or in search
  engines. When there is something, remove `sitemap: false` and `noindex: true` at its top, and add it to
  `nav_pages`.
- **Page not found** is `404.md`.

## When I change jobs

1. `_config.yml` → `hero` → `credentials`: the Now and Before lines.
2. `about/index.md` → Experience: end the old job's dates, and add the new one on top.
3. If the role changes: `_config.yml` → `author` → `role`, and `tagline`.
4. If the field changes: `description`, `author` → `bio`, and `hero` → `blurb` in the same file.

## Publish a change

**In the browser:** open the file on GitHub, press the pencil, make the change and press **Commit
changes**.

**On your computer,** in the site's folder:

```bash
git pull
git add about/index.md          # the files you changed
git commit -m "About: new job"
git push
```

The site updates a few minutes later. If it doesn't, open the **Actions** tab on GitHub. A red cross
means the build failed and the old version is still up; open it to read why. In `_config.yml`, the
usual cause is a lost space at the start of a line or a missing quote.

## Look before you publish

[Run the site on your computer](../README.md#run-it-locally). Two things to know:

- After changing `_config.yml`, stop it and start it again. Other files refresh by themselves.
- To see posts marked `published: false`, start it with `bundle exec jekyll serve -l --unpublished`.

## Add a project

Create `_projects/name.md`. The name becomes the address, `/projects/name/`.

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
