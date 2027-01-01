# The Writing section

[Back to the README](../README.md) · To write a post, start with [Add a post](ADD-A-POST.md)

How the section works, and the jobs that go beyond a single post.

Writing is split by topic, and every topic is reachable two ways on purpose.

**Topic pages** — `/blog/topics/<slug>/` — are real pages. They are linkable,
crawlable, in the sitemap, and they work with JavaScript switched off. Each one
is a stub in `blog/topics/` holding nothing but front matter and a single
`{% include writing-topic.html %}`, so the pages cannot drift apart.

**Filter chips** on `/blog/` do the same job without a page load: topic, year,
and a live search. The state
round-trips through the query string, so `/blog/?topic=statistics&year=2026` is
a link you can send someone.

The bar shows once `/blog/` has `filters_from` entries (4, in `blog/index.html`'s front matter), and
the year buttons once there are posts from two years. Parts 2 onward of a series have no card, so
they appear as rows under the cards when a search matches them (`_includes/writing-parts.html`).
Search looks at titles, summaries, topics, tags, headings and bold words
(`_includes/search-text.html`), not the full text.

Posts are listed newest first. Once there are `compact_until` entries (6, same place), they are also
grouped under year headings, and topic cards replace the one-line list of topics at the bottom.

## Adding a topic

1. Add an entry to `topics:` in `_config.yml` — `slug`, `label`, `blurb`.
2. Copy any file in `blog/topics/`, and change `topic:`, `title:` and
   `permalink:` to the new slug.

That is the whole job; counts, chips, cards and the topic grid all read from
`site.topics`. A topic with no posts yet has a page but no chip or card. It is named in the
"Also reading towards" line on the Writing page, and as a plain label on the home page.

> Pagination is deliberately **off**. The archive filters in the browser, so
> paging it would hide cards the filter is supposed to find, and would publish a
> second copy of the listing at `/blog/page2/`.

## A multi-part series

`_data/series.yml` lists the parts, their groups and which part comes before and
after each one (the order can fork). A post joins with `series: <key>` and
`part: <n>` in its front matter. Every part after the first also sets
`series_child: true`, which keeps it out of the home page and the Writing lists, so
the whole series shows as one card. The box at the top of each part and the links at
the bottom come from `_includes/series-box.html` and `series-nav.html`.

A series' `questions` entry names the page and the folder under `_data` that hold its interview
questions: `pipeline_questions/partNN.json` and `llm_questions/partNN.json`. They are written once
and shown twice, at the end of each part and all together on the questions page
(`_includes/questions-page.html`). `section` must be a heading id in that part, and `atlas` a topic
id in ML Atlas.

Each series also has a flow chart page whose text is written once: `/blog/pipeline-sheet/` from
`_data/pipeline_sheet.json` and `/blog/llm-sheet/` from `_data/llm_sheet.json`. Their pop-up card is
`_includes/sheet-pop.html`. After changing a data file, redraw its chart:

```bash
python3 tools/gen_sketch_sheet.py _includes
python3 tools/gen_sketch_llm_sheet.py _includes
python3 tools/gen_sketch_sheet_narrow.py _includes   # the phone version of both
```

Every number in the LLM series comes from `results/` in the ds-docs-rag repository.

## Hand-drawn diagrams

Sketches like the one in the statistical-power post are inline SVG includes:
real plotted geometry pushed through a turbulence displacement filter, lettered
in a handwriting face, on a fixed eggshell ground that does **not** invert with
the theme — dark mode only takes the glare off.

Every `_includes/diagram-*.html` is **generated**, from real numbers. So edit its generator
and re-run it, rather than nudging coordinates in the include. The names match:
`tools/gen_sketch_ds05.py` draws `diagram-ds05-*.html`. The power post is the exception:

```bash
python3 tools/gen_sketch.py _includes
```

Markup for one, in a post:

```html
<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-power-curves.html %}</div>
  <figcaption>One line on what the picture shows.</figcaption>
</figure>
```

`sketch--wide` lets the sheet break out of the 720px reading measure, which the
pen labels need; `sketch-frame` gives it the border and, on phones, a sideways
scroll so the sheet stops shrinking instead of becoming illegible. While it scrolls, a tap or the
"Full screen" link opens the whole sheet (`addSketchOpen` in `main.js`). A sketch starts at its left
edge; add `data-start="0.15"` to `sketch-frame` to start further in, as a share of its width.

Two things to keep in mind if you draw another:

- Give filters an explicit `filterUnits="userSpaceOnUse"` region. With the
  default bounding-box units, any horizontal or vertical line has a zero-area
  bbox, the filter region collapses to nothing, and the stroke silently
  disappears.
- Don't displace text. A handwriting face already reads as hand-made; running
  glyphs through the filter just melts them.

## Math

MathJax loads only on pages that ask for it: add `math: true` to the post's
front matter. `$$ ... $$` for display, `$ ... $` for inline. Both work: kramdown 2.x converts
`$$..$$` into `\[..\]` (block) or `\(..\)` (inline), which is exactly what
MathJax 3 reads, and it leaves single-`$` spans alone for MathJax to pick up via
the `inlineMath` config in `_layouts/default.html`.

Two things that do **not** work, both verified against kramdown 2.4.0:

- **Never write raw `\[ .. \]` or `\( .. \)` in markdown body text.** Kramdown
  treats the backslash as an escape and strips it, so `\( x^2 \)` reaches the
  browser as a literal `( x^2 )` and MathJax never sees a delimiter. They survive
  only inside a block-level HTML element, where kramdown passes the content
  through untouched. Just use `$$`.
- **Two dollar signs in one paragraph become math.** Because `$..$` is enabled as
  an inline delimiter site-wide, prose like "it cost $5 and then $10 more"
  typesets "5 and " as an equation. Put currency in backticks — MathJax skips
  `code` and `pre` — or keep it to one `$` per paragraph.
