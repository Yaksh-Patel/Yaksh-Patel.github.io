# Structure

[Back to the README](../README.md)

The main files; a few small includes are left out. Each include explains itself in a comment at its top.

```
_config.yml            identity, hero copy, focus cards, nav, collections
_layouts/
  default.html         shell: header, mobile nav, footer, no-flash theme script
  post.html            blog article
  project.html         project page (badge, spec rows, AI attribution)
_includes/
  icons.html           inline SVG sprite — no external icon requests
  project-card.html    one card, shared by homepage and Work page
  post-card.html       one card, shared by homepage, Writing and topic pages
  post-archive.html    posts grouped under year headings (used from 6 entries on)
  writing-toolbar.html search + topic + year filter chips
  writing-parts.html   parts of a series, shown as search results
  search-text.html     the words search looks through for one post
  writing-topic.html   the entire body of a topic page
  topic-nav.html       the topic grid, built from site.topics
  series-*.html        series box, part list, links to the next part, practice questions
  questions-page.html  the entire body of a series' questions page
  sheet-pop.html       the pop-up card on the flow chart pages
  project-shots.html   pictures on a project page
  hero-instrument.html the drift chart in the home hero
  page-end.html        closing block of a post or project: author, contact, what next
  run-label.html       says whether I ran a table or code block (pipeline series)
  test-label.html      says which test a number comes from (LLM series)
  diagram-*.html       hand-drawn inline SVG sketches for the posts
  social-links.html    GitHub / LinkedIn / Email button row
index.md               homepage sections (full_bleed: true)
about/ projects/ blog/ resources/ publications/
404.md
blog/topics/           one stub per topic — front matter plus one include
_posts/ _projects/      one Markdown file per post or project
docs/                  these guides (not part of the site)
_data/                 series parts, flow chart text, interview questions
tools/gen_sketch*.py   generate the hand-drawn SVG sketches (excluded from the build)
assets/css/main.scss   the whole design system
assets/images/         photo, share picture, project and resource pictures
assets/js/main.js      theme, nav, reveal, live search, full-screen sketches, smooth scrolling
```

## Layout flags

- `full_bleed: true` — content escapes the `.wrap` container so sections can span the
  viewport. Used by `index.md`; each section then wraps its own content.
- `narrow: true` — constrains to a ~720px reading measure. Set by default for posts and
  projects, and manually on Publications, 404, and the sheet and question pages in `blog/`.

Cards live in `_includes/` on purpose: the homepage and listing pages render the same
partial, so they cannot drift apart.

## Notes

- **Theme** is set by an inline script in `<head>` before first paint, so there's no flash
  of the wrong palette. `main.js` only handles the toggle and its label; the icons swap by CSS.
- **Icons** are one inline SVG sprite referenced with `<use href="#i-name">`; they inherit
  `currentColor`. Add new symbols to `_includes/icons.html`.
- **Reveal-on-scroll** is opt-in per element with `class="reveal"`, and is disabled under
  `prefers-reduced-motion`.
- **Writing filters** apply search, topic and year in one pass over the cards, reading
  pre-computed `data-` attributes rather than DOM text. A search also covers the parts of a series,
  which have no card. The filters mirror their state into the
  query string. A year heading whose posts are all filtered out hides itself.
- **Topic pages** are the no-JavaScript path to the same content, which is why both
  mechanisms exist.
- **Smooth scrolling** starts after the page has loaded: `main.js` adds `smooth-scroll` to `<html>`. A link that
  opens a page at a section has to jump, because a smooth scroll would land past it on a long post.
