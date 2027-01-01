<p align="center">
  <img src="assets/images/favicon.svg" width="64" alt="">
</p>

<h1 align="center">Yaksh Patel</h1>

<p align="center">
  I build machine learning systems that survive production.<br>
  This is my personal site: projects, writing and free study tools.
</p>

<p align="center">
  <a href="https://yaksh-patel.github.io/"><b>Visit the site</b></a> ·
  <a href="https://yaksh-patel.github.io/projects/">Work</a> ·
  <a href="https://yaksh-patel.github.io/blog/">Writing</a> ·
  <a href="https://yaksh-patel.github.io/resources/#atlas">The Atlas series</a>
</p>

<p align="center">
  <a href="https://github.com/Yaksh-Patel/Yaksh-Patel.github.io/actions/workflows/deploy.yml"><img src="https://github.com/Yaksh-Patel/Yaksh-Patel.github.io/actions/workflows/deploy.yml/badge.svg?branch=main" alt="Build and deploy status"></a>
</p>

Live at **https://yaksh-patel.github.io**

## What is on it

| Page | What is there |
|---|---|
| [Work](https://yaksh-patel.github.io/projects/) | Projects: what each one does, and how well it works |
| [Writing](https://yaksh-patel.github.io/blog/) | Long series and shorter notes, sorted by topic |
| [Resources](https://yaksh-patel.github.io/resources/) | Free study tools, starting with the Atlas sites |
| [About](https://yaksh-patel.github.io/about/) | Who I am and how to reach me |

It works on phones, and in light and dark.

## Built with

Jekyll site on GitHub Pages. Design direction: **engineering instrument** — cool ink
neutrals, one signal-teal accent, geometric display type over a humanist body face, and
monospace reserved strictly for metadata. Hairlines and a dot mesh instead of shadows.

One SCSS file holds the whole design, for both themes. There is no JavaScript framework.

## Run it locally

```bash
bundle install
bundle exec jekyll serve -l
```

Then open http://localhost:4000. `-l` is short for `--livereload`: the page refreshes when you save.

Needs Ruby ≥ 2.7 (Jekyll 4.3). macOS system Ruby is 2.6 — install a newer one via
`rbenv` or `brew install ruby` first.

## Deploy

Push to `main`. `.github/workflows/deploy.yml` builds with Jekyll and publishes to Pages.

> [!WARNING]
> **The SCSS compiles through Jekyll — never commit a built `assets/css/main.css`.**
> `main.scss` carries front matter, which is what tells Jekyll to compile it. A committed
> `main.css` sits at the same output path and silently shadows the compiled result, so the
> site ships a stale stylesheet while the build reports success. Both built files are
> gitignored for this reason.

## Change the site

| I want to… | Read |
|---|---|
| **Write a post** | [Add a post](docs/ADD-A-POST.md), start to finish |
| Change the home page | [Editing: Home](docs/EDITING.md#home) |
| Change About or my job | [Editing: About](docs/EDITING.md#about), [When I change jobs](docs/EDITING.md#when-i-change-jobs) |
| Add or change a project | [Editing: Work](docs/EDITING.md#work) |
| Change Resources | [Editing: Resources](docs/EDITING.md#resources) |
| Change my name, photo, links or the menu | [Editing: Every page](docs/EDITING.md#every-page) |
| Put a change live | [Publish a change](docs/EDITING.md#publish-a-change) |

More detail, when you need it:

| Page | What is in it |
|---|---|
| [The Writing section](docs/WRITING.md) | How search and topics work, new topics, multi-part series, hand-drawn diagrams and math |
| [Design tokens](docs/DESIGN.md) | Colours and type, and the rule for changing them |
| [Structure](docs/STRUCTURE.md) | What each folder and file does, layout flags and notes |

<p align="center"><sub>
  Also by me: <a href="https://yaksh-patel.github.io/ml-guide/">ML Atlas</a> ·
  <a href="https://yaksh-patel.github.io/sql-atlas/">SQL Atlas</a> ·
  <a href="https://yaksh-patel.github.io/case-atlas/">Case Atlas</a>
</sub></p>
