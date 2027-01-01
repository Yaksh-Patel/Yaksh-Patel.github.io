# UI and design critique

> **A record, not a guide.** This is the review the December 2026 redesign was built from. Most of it
> has been built since, so the site no longer looks as described here. To change the site, see
> [Editing the site](EDITING.md).

Written 2026-12-13 from 130 screenshots of the **live site** (https://yaksh-patel.github.io):
13 pages (home, about, work, three project pages, writing, two topic pages, one post, resources,
publications, 404), light and dark, at 1440×900 and 390×844, plus 1280×800 in light; each page as
a first-viewport `-fold` and a whole-page `-full`. They are in
`/private/tmp/claude-501/s/636787723425/scratchpad/shots/personal/`
(`<theme>-<width>-<page>-<fold|full>.png`). Sixteen extra captures made for this pass (reveal
sections properly triggered, mobile menu open, card hover, JavaScript off) are in
`/private/tmp/claude-501/s/636787723425/scratchpad/shots2/`; the script is `shoot2.cjs` one folder
up. Motion was read from `assets/css/main.scss` and `assets/js/main.js`, since screenshots are
stills. Read-only pass: nothing here is built yet.

> Housekeeping: `docs` is in `exclude:` in `_config.yml`, so this file is not published.

## Overall impression

The craft is good. The token system is disciplined, light and dark are both finished, the type
pairing (Space Grotesk over IBM Plex Sans, JetBrains Mono for labels) has a recognisable voice,
the headline "I build machine learning systems that survive production." is a real position
rather than a job title, the theme switch (a circle growing from the toggle) is the one moment of
delight, and the hand-drawn power diagrams in the post are the best thing on the site by a
distance. The writing in the project pages ("What I actually contributed") is honest and specific.

What is missing is **evidence, and anything to look at**. Outside one blog post there is not a
single image, chart, screenshot or diagram on the site: every page is mono labels, hairlines and
white cards of text. The "engineering instrument" direction has been executed as "a well-typeset
form", and an instrument with no readout is just a panel.

**The single biggest problem: the site makes a strong claim in the first screen and then shows
the wrong proof, or none.** The hero says production ML for credit, fraud and risk. The first
proof a visitor scrolls to ("Selected work") is two AI-built Android side projects, with the only
ML project third and thin; Writing shows one post next to four shelves marked "nothing yet"; the
two strongest public artefacts he owns (ML Atlas, SQL Atlas) are not on the home page at all;
and the three names that do the most work for a recruiter (PayZen, Goldman Sachs, IIT Kharagpur)
are set in the faintest colour on the page (2.8:1 contrast) at 13 px. On a phone the first
screen is a photo, a headline and half a paragraph, with the button below the fold. A hiring
manager who gives this ten seconds leaves with the headline and no reason to believe it.

Most of the fix is ordering, hierarchy and a few visuals, not a redesign.

## Ranked issues

Effort: S = under an hour or two, M = half a day, L = a day or more. "A11y risk" is the risk the
change poses to contrast, keyboard and screen-reader behaviour (several items reduce an existing
risk; that is said where true).

1. **Home · "Selected work" leads with the wrong work.** Projects sort by date, so the home page
   shows FocusFriction and Nothing Widgets (both badged AI-BUILT, both Android) first and "Credit
   Default Prediction Pipeline" third, starting at y ≈ 2,010 px on desktop and about 3,300 px into
   a 4,837 px page on a phone (`shots2/light-1440-home-full.png`, `shots2/light-390-home-full.png`).
   Directly under a headline about production ML this reads as "his selected work is two
   vibe-coded phone apps". **Change:** add `featured: true` and `weight: <n>` to project front
   matter; in `index.md` show `where: "featured", true | sort: "weight"`, Applied ML first. Lab
   projects appear on home as one compact row ("AI Lab: FocusFriction · Nothing Widgets →"), not
   as two 325 px cards. On `/projects/` keep the Applied ML / AI Lab split as it is. Effort S.
   A11y risk none. *Owner decision:* which projects are featured, and whether one or two more
   sanitised case studies from real work can be written; one Applied ML card is thin support for
   the claim however it is ordered.

2. **Home hero (phone) · no call to action and no readable credentials in the first screen.** At
   390×844 the first viewport is: header 58 px, 56 px of padding, a 132×156 portrait on its own
   row, a two-line eyebrow, the headline, the name line, the tenure line and six lines of blurb.
   "See the work" starts at y ≈ 880, below the fold; LinkedIn and Email wrap to a second button
   row at y ≈ 957 (`light-390-home-fold.png`, `shots2/light-390-home-full.png`). **Change:** under
   900 px, drop the standalone portrait row: put a 56 px rounded-square portrait inline at the
   left of the name line (name 16 px Space Grotesk 600, affiliations under it). Cut hero top
   padding from 56 to 28 px. Hide the eyebrow under 560 px (it repeats the tenure line, see 3).
   Clamp the blurb to its first sentence on phones (second sentence in a `<span class="hero-more">`
   hidden under 560 px). Buttons: "See the work" full width, then GitHub / LinkedIn / Email as
   three equal icon-plus-label buttons in one row (`grid-template-columns: repeat(3, 1fr)`).
   Target: primary button fully visible above 760 px. Effort M. A11y risk low (the hidden sentence
   should be `display: none`, not clipped, so screen readers and sighted users get the same text).

3. **Home hero · the credentials are the quietest thing in it, and the copy says the same thing
   three times.** "Yaksh Patel — PayZen · ex-Goldman Sachs · IIT Kharagpur" is 13 px mono with the
   affiliations in `--text-faint`; the eyebrow reads "Data Science & Analytics · Machine Learning ·
   Risk Management" and, 280 px lower, the tenure line reads "years in data science, machine
   learning and risk" (`light-1440-home-fold.png`). **Change:** replace the name line and tenure
   line with one credential row directly under the headline: three items separated by hairlines,
   each a mono label over a value in `--text` 15 px Plex 500: `NOW` Senior Data Scientist, PayZen ·
   `BEFORE` Goldman Sachs (Apple Card, GM Card) · `EDUCATION` IIT Kharagpur. Keep "4.5+ years" as a
   fourth item (number in Space Grotesk 600, accent). Shorten the eyebrow to the name ("Yaksh
   Patel") so the page states whose site it is in readable type, or drop it. Stacks to a 2×2 grid
   under 560 px. Effort M (`index.md`, `_config.yml` → `hero`, Hero block of `main.scss`). A11y
   risk none; fixes a contrast failure. *Owner decision:* exact wording of the three credentials.

4. **Home hero (desktop) · the right 45 % of the first screen is empty.** The text column ends
   at x ≈ 770; a 176×208 portrait sits alone at x 1106–1282; nothing else occupies the 510 px
   to its left or the 330 px below it. `max-width: 20ch` forces the headline onto three lines
   while half the row is unused; 150 px of nothing separates the buttons from "01 What I work on"
   (`light-1440-home-fold.png`, same at 1280). **Change:** make `.hero-inner` a 7 / 5 grid with
   `align-items: center`. Right column: one "instrument" card (`--surface`, 1 px `--border`,
   16 px radius, 360–400 px wide) holding the portrait at 96 px beside the name, and under it a
   small animated readout that illustrates the headline: an inline SVG of a model's weekly PSI
   line with a threshold hairline, a point that crosses it and a mono "DRIFT · wk 31" flag (drawn
   with `stroke-dashoffset` over 1.2 s, flag pops at the end; static under reduced motion,
   `aria-hidden`). This is the site's stated direction made literal: an instrument with a
   readout. Hero bottom padding 68 → 40 px so the next section's heading sits clearly in the
   first viewport at 900 px tall. Effort L (new `_includes/hero-instrument.html`, Hero block of
   `main.scss`). A11y risk low. *Owner decision:* whether the readout is this drift chart, a
   pipeline diagram, or something from real (sanitised) work; and whether the brick-wall photo
   stays (it is fine, but it is being asked to fill a hole it cannot fill at 176 px).

5. **Global · with JavaScript off or broken, every page section below the hero is invisible.**
   `.reveal { opacity: 0 }` is unconditional and only `main.js` adds `.is-visible`. With JS
   disabled the home page is the hero followed by 2,400 px of blank page and the footer
   (`shots2/nojs-1440-home-full.png`); the same happens to Work and Resources, and to any reader
   whose script fails to load. It also bit the original capture run: the `*-home-full.png`,
   `*-work-full.png` and `*-resources-full.png` files in `shots/personal/` show blank bands where
   cards had not been revealed. **Change:** the inline theme script in `_layouts/default.html`
   also sets `document.documentElement.classList.add('js')`; scope the hidden state to
   `.js .reveal`. Add a safety net in `initReveal`: after 2.5 s, mark everything visible. Effort
   S. A11y risk none; removes one.

6. **Global · `--text-faint` fails contrast and is used for information.** Light: `#8798a2` is
   2.8:1 on `--bg`, 2.98:1 on white. Dark: `#67787f` is 4.22:1 on `--bg`, 3.9:1 on `--surface`.
   It colours the hero affiliations, every eyebrow, spec labels (STACK / MY ROLE, at 9.6 px),
   dates and read times in post meta, "NOTHING YET" / "1 NOTE", filter labels, figure captions
   and the footer, at sizes from 9.3 to 11.8 px. WCAG AA needs 4.5:1 at these sizes. **Change:**
   light `--text-faint: #60727a` (4.71:1 on `--bg`, 5.02:1 on white); dark `--text-faint:
   #7d8e96` (5.71:1 on `--bg`, 5.27:1 on `--surface`). That leaves faint only a little lighter
   than muted in light mode, which is the honest outcome: let caps, tracking and size carry the
   label / value distinction rather than a colour that cannot be read. Raise the mono floor to
   11 px (see 16). Effort S (token block of `main.scss`). A11y risk none; fixes the largest one
   on the site.

7. **Writing index · the page's main message is how little is written.** Above the fold at
   1440×900: a four-line intro, then five topic cards, four labelled "NOTHING YET" and still
   carrying a "Read →" link to an empty page, with Philosophy orphaned on a second row. Below
   that a search box, a count ("1 NOTE"), six topic chips (four disabled, each showing "0"), a
   year heading with "1 NOTE" again, and finally the one post at y ≈ 1,185
   (`light-1440-writing-full.png`). On a phone the five topic cards stack to about 1,100 px and
   the post starts at about 1,900 of 2,332 px (`light-390-writing-full.png`). The architecture is
   built for fifty posts and there is one. **Change:** make the layout depend on the count, in
   Liquid, no plugin: while `site.posts.size < 6`, `blog/index.html` leads with the posts (the
   newest as a feature card, see 8), drops `writing-toolbar.html` entirely, and renders topics as
   one quiet line under the posts ("Also reading towards: ML Systems · Mathematics · Psychology ·
   Philosophy") with links only for topics that have posts. At 6+ posts the current layout
   returns, with posts above topics. In `topic-nav.html`, never print "NOTHING YET" or a "Read →"
   on an empty topic. Shorten the intro to two lines. Effort M. A11y risk low (disabled chips
   disappear, which removes four focus-skipping controls). *Owner decision:* whether empty topics
   are shown at all; they read as promises.

8. **Post cards and the home Writing section · the best visual on the site is never shown outside
   the post.** The power-curves sketch is distinctive and immediately signals "this person
   explains things well", but the card for that post is a full-width white box with a title, one
   line and four grey tags (`shots2/light-1440-home-full.png`, Writing section). **Change:** an
   optional `card_image:` (or `card_include:` for an inline SVG) in post front matter; when
   present, `_includes/post-card.html` renders a feature layout: sketch thumbnail at the right
   (40 % width, eggshell ground, 10 px radius, cropped with `object-fit: cover` or a `viewBox`
   crop), text at the left; stacks image-first under 720 px. The newest post on home and on
   `/blog/` uses it. On hover the thumbnail scales 1.02 over 240 ms. Effort M. A11y risk low
   (thumbnail `aria-hidden`; the title link stays the accessible name).

9. **Work · project cards are spec sheets: long lines, repeated data, no picture.** Each card is
   1,124 px wide and about 325 px tall; descriptions run to roughly 145 characters per line (the
   `--measure: 68ch` token exists and is used nowhere); the Stack row and the tag row list the
   same things twice ("Python · XGBoost · Optuna · MLflow" then Python / XGBoost / MLflow chips);
   "My role" and "Built with" are identical on both lab cards; "Status: Completed" tells nobody
   anything (`shots2/light-1440-work-full.png`). The AI Lab note is three paragraphs at the same
   145-character measure before any lab project appears, and on a phone it is about 600 px of
   grey text (`shots2/light-390-work-full.png`). FocusFriction and Nothing Widgets are visual
   products with no screenshot anywhere. **Change:** card = two columns at ≥ 900 px: left (max
   62ch) title, one-line description, a single "what it proves" line in `--text`, tags; right a
   16:10 media slot (`image:` front matter: app screenshot, or for the credit pipeline a small
   results panel: "AUC 0.831 · Gini 0.662 · KS 0.51 · PSI 0.08" as four stat tiles). Drop the
   spec table from cards (it stays on the project page); drop tags that repeat the stack. Lab
   projects sit two-up in a grid. Cap `.lab-note` at 68ch and cut it to the lead plus two
   sentences with "More →" opening the rest in a `<details>`. Effort M–L
   (`_includes/project-card.html`, `projects/index.html`, Cards block of `main.scss`,
   `_projects/*.md`, new `assets/images/projects/`). A11y risk low (`<details>` is keyboard-
   native; images need alt text). *Owner decision:* supplying two or three app screenshots, and
   whether the credit project's numbers may be shown on a card.

10. **Post and project pages · the title is jammed against the header.** `.post-header` has no
    top padding, so the h1's cap height starts about 6 px under the 62 px sticky header, while
    every other page gives its title 58 px (`light-1440-post-power-fold.png`,
    `light-1440-proj-focus-full.png`, and on phones `light-390-post-power-full.png`). It looks
    like a scroll position bug. **Change:** `.post-header { padding-top: 56px }` (36 px under
    720 px), and above the h1 a mono breadcrumb in the same style as topic pages: "Writing /
    Statistics" on posts, "Work / AI Lab" on projects, which also gives both page types a way
    back that they lack today. Effort S (`_layouts/post.html`, `_layouts/project.html`, shell
    block of `main.scss`). A11y risk none (wrap the breadcrumb in `<nav aria-label="Breadcrumb">`).

11. **Post and project pages · emoji, an unstyled link and tags that break mid-word.** Three
    separate defects in the two layouts. (a) Meta rows use 📅 and ⏱, link buttons use ⌥ 🚀 📄:
    colour emoji in a system whose README says icons are one inline SVG sprite
    (`light-1440-post-power-fold.png`). (b) `.project-link` is styled only inside `.project-card`,
    so on a project page "⌥ GitHub" is a bare teal text link, the only route to the code
    (`light-1440-proj-focus-full.png`). (c) `.post-tags` is a flex row only inside `.post-card`; in
    the layouts the tags are inline spans, so on a phone "AI-Assisted" and "a-b-testing" break
    across two lines inside the pill (`light-390-proj-focus-full.png`,
    `light-390-post-power-full.png`). Also on phones the post meta orphans "· ⏱ 7 MIN READ" onto
    a second line starting with a stray dot. **Change:** (a) add `i-calendar`, `i-clock`,
    `i-external` to `_includes/icons.html` and use them at 13 px, or drop the icons: the mono
    caps already say "metadata". (b) project page gets a proper `.btn` row: "View on GitHub"
    with the GitHub icon. (c) hoist `.post-tags { display: flex; flex-wrap: wrap; gap: 5px }` out
    of `.post-card` and give `.tag` `white-space: nowrap`. Make separators `::before` on items
    after the first with `flex-wrap` so a wrapped line never starts with a dot. On posts, print
    the topic label ("Statistics") and link it, as the card does, rather than the raw slug.
    Effort S. A11y risk none (emoji are currently read aloud as "calendar", "stopwatch").

12. **Post and project pages · they end at a tag row.** After the last paragraph there are four
    grey tags and the footer: no author line, no next thing to read, no route to Work, Writing or
    contact (`light-1440-post-power-full.png`). A reader who arrives from a shared link, which is
    how most readers arrive, has nowhere to go. **Change:** a closing block in both layouts: a
    hairline, then a 56 px portrait + "Yaksh Patel — data science, ML and risk. PayZen, ex-Goldman
    Sachs." with LinkedIn / Email links, then "Next" / "Previous" as two cards (Jekyll's
    `page.next` / `page.previous`; for one post, show "More writing →" and the ML Atlas link
    instead). Effort S–M. A11y risk none.

13. **Resources · a factual error, and the two most impressive things on the site are shown as
    paragraphs.** The SQL Atlas band says "40 interview-style PostgreSQL problems"
    (`shots2/light-1440-resources-full.png`); the SQL Atlas site and its own docs say 107. Each
    band is a 280–300 px card whose right 40 % is empty apart from one button; neither shows what
    the product looks like, though both are polished interactive sites. On a phone the SQL band
    ends in "Start practising" right after telling the visitor it is "built for desktop browsers"
    (`shots2/light-390-resources-full.png`). **Change:** fix the count (better: put counts in
    `_config.yml` under a `resources:` list so the About page and this page read one number).
    Fill the band's right side with a browser-framed screenshot (16:10, 1 px border, 10 px radius,
    light and dark variants swapped by `[data-theme]`), overlapping the band's
    bottom edge by 16 px; replace the generic chips with three stat tiles ("54 topics", "107
    problems", "runs in your browser"). On hover the screenshot rises 6 px over 240 ms. Under
    720 px the screenshot goes above the text and the SQL button's label becomes "Open (best on
    desktop)". Effort M (`resources/index.html`, Feature bands block of `main.scss`, four
    images). A11y risk low (alt text on screenshots). *Owner decision:* confirming the count and
    capturing the screenshots.

14. **Sharing · links to the site unfurl with no image, and the portrait is a 1.4 MB download.**
    The built home page carries `twitter:card = summary` and no `og:image`, so a link pasted into
    LinkedIn, Slack or WhatsApp shows a bare title. Separately `assets/images/avatar.jpg` is
    1333×2000 and 1,382,867 bytes, displayed at 176×208 (132×156 on phones) with no `width` /
    `height`, so it is the slowest thing on the first screen on mobile data and shifts layout
    when it lands. **Change:** a 1200×630 share card (name, headline, three credentials, the mark,
    on `--bg` with the dot mesh) at `assets/images/og.png`, wired with `image:` under a
    `defaults:` scope in `_config.yml` (jekyll-seo-tag reads it; no new plugin) so the card
    becomes `summary_large_image`; posts may override with their sketch. Export the avatar at
    352×416 and 704×832 (JPEG ≈ 30–90 KB), serve with `srcset`, add `width`, `height` and
    `fetchpriority="high"`. Effort S. A11y risk none. *Owner decision:* approving the card design.

15. **About · the CV is under a wall of prose, the employer is the quietest line, and there is no
    face or download.** "Experience" starts at y ≈ 970 at 1440 and about 1,450 on a phone, after
    four paragraphs that largely restate the home hero (`light-1440-about-full.png`,
    `light-390-about-full.png`). In each timeline entry the job title is the bold line and the
    company is 14 px `--text-muted` beneath it, so the eye reads "Associate", not "Goldman
    Sachs". The page is a 720 px column with 360 px empty on either side, no portrait, and no CV
    / résumé link anywhere on the site. **Change:** page header becomes a two-column band at
    ≥ 900 px: left the name, role line, a two-sentence lead and a button row ("Download CV",
    LinkedIn, Email); right the portrait at 200×236. Then Experience immediately, with each entry
    as "**PayZen** · Senior Data Scientist" (company in Space Grotesk 600 `--text`, title in
    Plex 500 `--text-muted`, period right-aligned in mono on the same row at ≥ 720 px). Move the
    long bio below Education under an "Approach" heading. Toolkit: keep, but as four columns at
    ≥ 900 px instead of a 460 px-tall stack. Effort M (`about/index.md`, About block of
    `main.scss`). A11y risk none. *Owner decision:* whether to publish a CV PDF, and the bio edit.

16. **Type · too many sizes at the small end, and most labels are under 11 px.** Mono text is
    set at .58, .6, .62, .64, .66, .68, .7, .72, .74 and .82 rem: ten sizes between 9.3 and
    13.1 px, most of them within half a pixel of a neighbour. Chips are 10.2 px, spec labels
    9.6 px, the AI badge 9.3 px. Body and heading sizes are similarly ad hoc (.85, .875, .89, .9,
    .93, .95, 1, 1.0125, 1.02 rem for body; 1.04, 1.06, 1.1, 1.12, 1.16 for card titles).
    **Change:** size tokens at the top of `main.scss`: `--fs-label: .6875rem` (11 px, mono caps),
    `--fs-meta: .75rem` (12 px, mono), `--fs-small: .875rem`, `--fs-body: 1rem`, `--fs-lead:
    1.125rem`, `--fs-h3: 1.125rem`, `--fs-h2: 1.5rem`, `--fs-h1: clamp(2rem, 4vw, 2.75rem)`,
    `--fs-display: clamp(2.25rem, 5.4vw, 3.75rem)`; replace every literal. Card titles all
    become `--fs-h3`; card body `--fs-small` → 15 px on project and post cards, which are read,
    not scanned. Effort M (mechanical, whole stylesheet). A11y risk none; improves legibility.

17. **Motion · one good transition and otherwise fades.** What exists: the 480 ms circular theme
    reveal, a 600 ms fade-and-rise on `.reveal` blocks (no stagger, same for everything), 180–
    220 ms colour and 1–2 px lift on hover, the logo tile's small rotate, an arrow nudge on topic
    cards. The hero, the one screen everyone sees, does not move at all; the tenure number just
    appears; the mobile menu snaps open; page changes are hard cuts. The owner wants expressive
    motion and the site currently reads as static. **Change:** (a) hero entrance on load:
    eyebrow, headline (line by line, 12 px rise + fade, 420 ms, 70 ms stagger), credential row,
    buttons, then the instrument card drawing its line (item 4); total under 1.3 s. (b) The
    accent underline under "that survive production." draws left to right over 500 ms after the
    headline lands (`background-size` from `0 2px` to `100% 2px`), replacing the static inset
    shadow. (c) Tenure counts up from 0 to 4.5 over 700 ms. (d) `.reveal` children stagger 60 ms
    inside grids and lists (set `--i` per child in Liquid with `forloop.index0`, `transition-
    delay: calc(var(--i) * 60ms)`), cut the duration to 420 ms. (e) Section hairlines
    (`.sec-line`) grow from the heading outward, `scaleX(0 → 1)`, 600 ms, when the head reveals.
    (f) Cross-page transitions with `@view-transition { navigation: auto; }` and a 180 ms
    cross-fade, keeping the header fixed via `view-transition-name`; CSS only, ignored where
    unsupported. (g) Mobile menu: height + fade 220 ms, links stagger 30 ms. All of it inside
    the existing reduced-motion rule; (a)–(c) also skip when the tab was opened in the
    background. Effort M. A11y risk low.

18. **Home · "What I work on" is 300 px of claims (1,000 px on a phone) between the headline and
    any proof, with confusing numbering.** Three cards of abstract prose that rephrase the hero
    blurb, each with four chips; section "01" contains cards numbered "01 02 03" in the identical
    mono-teal style, immediately followed by section "02" (`light-1440-home-full.png`,
    `shots2/light-390-home-full.png`). **Change:** move Selected work above it so proof follows
    claim. Compress the focus section to a three-column strip of title + one sentence (no chips,
    no inner numbers), or better, tie each to evidence: each column ends in a link ("→ Credit
    default pipeline", "→ Statistical power, drawn", "→ FocusFriction"). Under 720 px the three
    become a single card with three hairline-separated rows, about 360 px total. Effort S–M
    (`index.md`, `_config.yml` → `focus_areas`, Focus block of `main.scss`). A11y risk none.
    *Owner decision:* the one-sentence versions.

19. **Cards · the whole card reacts to hover but only the title text is a link.** Project, post
    and topic cards lift 2 px and turn their border accent anywhere the pointer is
    (`shots2/light-1440-home-hovercard.png`), which promises the card is clickable. On project and
    post cards only the h3's text is; clicking the description or the 1,000 px of empty card to
    its right does nothing. **Change:** stretched link: `.post-card, .project-card { position:
    relative }`, `h3 a::after { content: ""; position: absolute; inset: 0; }`, and
    `.project-link, .post-category, .tag { position: relative; z-index: 1 }` so inner links still
    work. Add `:focus-within` to the hover style so keyboard users get the same border. Effort S.
    A11y risk low (one link per card, name unchanged).

20. **Topic pages · the "Other topics" heading collides with the content above it, and the grid
    lists the page you are on.** On `/blog/topics/statistics/` the last post card ends at y = 696
    and the "Other topics" heading sits at y = 707: about 10 px, against 26–36 px everywhere else;
    same against the empty-state box on Philosophy (`light-1440-topic-stats-full.png`,
    `light-1440-topic-philosophy-full.png`). The grid under "Other topics" includes the current
    topic as a tinted "You are here" card, which makes five cards and an orphan row. **Change:**
    add `sec-head--spaced` (48 px) to that heading in `_includes/writing-topic.html`; pass the
    current slug to `topic-nav.html` as an exclusion so four cards fill one row at 1180 px; skip
    empty topics as in 7. Effort S. A11y risk none.

21. **Phone · wide figures and code scroll sideways with no cue, and the key half of the diagram
    is off-screen.** The sketch keeps a 620 px minimum width inside a 350 px frame, so the reader
    sees the null curve and a clipped "th…" where "the decision rule" begins; POWER, the point of
    the picture, is to the right with nothing to say so. The four-panel sketch shows panels 1 and
    3 and slivers of 2 and 4. ASCII diagrams and the file tree on project pages are cut the same
    way (`light-390-post-power-full.png`, `light-390-proj-focus-full.png`). **Change:** a right-
    edge fade on `.sketch-frame` and `pre` when scrollable (20 px gradient to the frame colour,
    removed at scroll end by a 6-line scroll listener or `animation-timeline: scroll()`), plus a
    one-time mono hint under the figure on touch widths: "← swipe →". For the four-panel sketch,
    emit a stacked layout from `tools/gen_sketch.py` for narrow screens (one panel per row,
    shown with `<picture>`-style `display` swap). Add `tabindex="0"` and `role="region"` with an
    `aria-label` to scrollable frames. Effort S for the cue, M for the stacked variant. A11y risk
    none; the tabindex fixes keyboard scrolling.

22. **Mobile navigation · no current page, small targets, no motion.** The open menu lists five
    links with no indication of which page you are on (the desktop nav has the accent underline;
    the mobile list gets neither the class nor `aria-current`); the hamburger and theme buttons
    are 34×34 px against the 44 px guideline; the icon stays a hamburger when open and the label
    stays "Open menu"; the panel appears with `display: block` (`shots2/light-390-home-menu.png`,
    `_layouts/default.html`). **Change:** same `active` / `aria-current` logic as the desktop
    list, shown as a 2 px accent bar at the left of the row; `.icon-btn` 40×40 with a 44 px hit
    area (`::after { inset: -2px }`); swap to an `i-close` icon and "Close menu" when open;
    animate per 17 (g); close on link click. Effort S. A11y risk low; improves.

23. **Short pages and loose ends · footer floats mid-screen; an empty page is published.** On
    Publications and 404 the footer sits at y ≈ 380–470 with half a screen of blank page beneath
    it (`dark-1440-publications-fold.png`, `light-390-404-fold.png`). Publications is not in the
    nav but is live and in the sitemap, and says only "Nothing listed yet." **Change:** `body {
    min-height: 100dvh; display: flex; flex-direction: column } main { flex: 1 }`. Publications:
    add `sitemap: false` and a `noindex` robots meta (both supported by the installed plugins) or
    delete the page until there is something to list. Give the 404 two more exits (Work, Writing)
    under the button. Footer: add the five nav links and an RSS link (`/feed.xml` is generated by
    jekyll-feed but linked nowhere; also add `{% feed_meta %}` to the head). Effort S. A11y risk
    none. *Owner decision:* keep or delete Publications.

24. **Dark theme · chips sink into cards.** Chips and tags use `--bg-alt` (`#0f1519`), which is
    darker than the `--surface` (`#12181c`) they sit on, so pills read as faint smudges rather
    than objects (`shots2/dark-1440-home-full.png`, focus cards and project tags). The fixed
    eggshell sketch is also a bright slab in an otherwise near-black page at `brightness(.9)`
    (`dark-1440-post-power-full.png`); that one is a stated choice and it mostly works, but .9
    is timid. **Change:** a `--chip-bg` token: light `#eceff2` (unchanged), dark `#1c252b`
    (text on it 6.0:1); sketch frame in dark `brightness(.84) saturate(.9)`. Effort S. A11y risk
    none.

25. **Loading and small a11y gaps.** (a) Fonts arrive through `@import url(...)` at the top of
    `main.scss`, so the browser discovers them only after downloading the stylesheet, despite the
    `preconnect` hints; Caveat (the handwriting face) is downloaded on every page though only
    sketches use it. (b) MathJax 3 (`tex-svg.js`) loads on every page including home. (c) There
    is no skip link, though `<main id="main">` is ready for one. (d) `.search-bar input:focus {
    outline: none }` with no replacement: the Writing search field shows no keyboard focus.
    **Change:** (a) move the Google Fonts request to a `<link rel="stylesheet">` in
    `_layouts/default.html`, without Caveat; load Caveat only when `page.sketch` (or the post
    layout) asks for it. (b) wrap the MathJax block in `{% if page.math %}` and set `math: true`
    on the power post. (c) add a visually-hidden-until-focused "Skip to content" link as the
    first element in `<body>`. (d) `.search-bar:focus-within { border-color: var(--accent);
    box-shadow: 0 0 0 3px var(--accent-line) }`. Effort S. A11y risk none; all four reduce it.

## Direction: what "very good" looks like here

The "engineering instrument" direction is right for this person and should stay: cool neutrals,
one teal, hairlines, mono for metadata. Where it is hurting is that it has been read as a ban on
anything pictorial. I would amend it in two places, deliberately. First, **instruments show
readings**: charts, small diagrams, stat tiles and product screenshots are not ornament, they are
the content of an ML portfolio, and the rule "hairlines and a dot mesh instead of shadows and
ornament" should not exclude them. Second, **mono is metadata only, and metadata must be
readable**: the current system leans on 9–10 px mono in a 2.8:1 grey so heavily that the page's
most valuable facts end up in it.

**Layout.** Keep the two widths (1180 px wide, 720 px reading) but use the wide one as a grid
rather than as a very long line: wide pages pair a text column capped at 62–68ch with a media or
data column. No text block anywhere exceeds 68ch (wire up the unused `--measure` token). Every
page title starts 56 px below the header; every page ends with somewhere to go next.

**Type.** One scale with named roles (item 16). Space Grotesk for headings, big numbers and
company names; IBM Plex Sans for anything read as a sentence, at 15–16 px minimum; JetBrains
Mono at 11 or 12 px only, for labels, dates and tags. The handwriting face stays inside sketches.

**Spacing.** A 4 px base with named steps (4 / 8 / 12 / 16 / 24 / 32 / 48 / 72). Sections 72 px
apart on desktop and 48 px on phones; a heading is always closer to what it introduces than to
what precedes it (item 20 is the visible violation). Cards pad 24 px (20 px on phones).

**Colour.** Tokens stay, with the faint grey corrected and a chip token added. Teal remains the
only hue in the chrome; the amber `--accent-2` that already exists in both themes and is unused
becomes the single "signal" colour inside data visuals (the threshold crossing in the hero
readout, a highlighted stat), never in navigation or buttons. Sketches keep their own inks on
eggshell. One surface per page gets `--accent-soft` as a landing place (the hero instrument
card, the featured post, the first resource band).

**Motion.** Three tiers on the existing easing (`cubic-bezier(.22, .61, .36, 1)`). *Feedback*
(hover, press, focus, menu): 140–220 ms. *Entry* (reveal blocks with 60 ms staggers, hairlines
growing, thumbnails): 320–420 ms, a section never taking more than about 700 ms to finish.
*Signature* (hero entrance, the readout drawing itself, the theme circle, count-ups): up to
1.3 s, once per page load, never delaying a click. Things draw, count or unfold; nothing bounces
or loops. Cross-page navigation cross-fades with the header held still. All of it off under
reduced motion, and content is visible without JavaScript.

**The home page.** One screen that answers who, what and why believe it. Left: the headline
(with its underline drawing in), then a credential row in readable type: now at PayZen, before
at Goldman Sachs, IIT Kharagpur, 4.5+ years; then one sentence, then "See the work" and three
contact buttons. Right: an instrument card with the portrait and a small animated readout that
makes "survive production" literal. On a phone the same content fits above 760 px with the
portrait reduced to an avatar beside the name. Directly below, **proof before claims**: one or
two featured Applied ML projects as two-column cards with a results panel or diagram, then the
newest post as a feature card carrying its sketch, then a one-line AI Lab row. "What I work on"
shrinks to a three-column strip whose columns link to that evidence. The page closes with a
contact band whose primary button is Email (GitHub is not a way to get in touch). The owner's
rule that open resources live on `/resources/` and not on home is a reasonable one for feature
bands, but I would challenge it at the level of a single line: ML Atlas (54 topics) and SQL
Atlas (107 problems) are the most convincing public evidence he has, and a recruiter who never
opens the Resources tab never learns they exist. A one-row "Open resources: ML Atlas · SQL Atlas
→" under Writing, linking to `/resources/`, respects the rule's intent and closes that gap. That
is his call.

## Quick wins (S effort, high value)

1. Content visible without JavaScript (item 5).
2. Readable `--text-faint` in both themes (item 6).
3. Reorder Selected work with `featured` / `weight` (item 1).
4. Title spacing and breadcrumb on posts and projects (item 10).
5. Emoji out, GitHub button styled, tags stop breaking mid-word (item 11).
6. Correct the SQL Atlas count on Resources (item 13, the copy half).
7. Share image and a right-sized portrait (item 14).
8. Whole-card click target with matching focus style (item 19).
9. "Other topics" spacing and current-topic exclusion (item 20).
10. Footer pinned to the bottom; Publications out of the sitemap (item 23).
11. Mobile menu: current page, 40 px buttons, close icon (item 22).
12. Dark chip token (item 24) and the four loading / a11y fixes (item 25).
13. Scroll cue on sketches and code blocks on phones (item 21, the cue half).

## Implementation batches

Every batch needs CSS and there is one stylesheet. `assets/css/main.scss` is already divided
into banner-commented blocks (Tokens, Reset & base, Layout primitives, Header, Hero, Focus cards,
Cards, Feature bands, Page headers & article shells, About page, Writing, Sketches, Contact band
/ footer, Reveal, Responsive); each batch below owns named blocks and edits only those, adding
its own media queries at the end of its block rather than in the shared Responsive block. If
that proves fragile, Batch A can first split the file into `_sass/` partials (`@import` from
`_sass/` is built into Jekyll, no plugin). Batch A should land first or its token names should
be agreed up front (`--fs-*`, `--chip-bg`, the `.js` class), since the others use them.

**Batch A · global foundation.** Items 5, 6, 16, 22, 23 (footer, sticky layout), 24, 25, plus
17 (d) (e) (f) (g) and the shared shell fixes from 10 and 11 (c).
Files: `assets/css/main.scss` (Tokens, Reset & base, Layout primitives, Header, Page headers &
article shells, footer, Reveal, Responsive), `_layouts/default.html`, `assets/js/main.js`
(`initNav`, `initReveal`), `_includes/icons.html`, `_config.yml` (only `defaults:` for the share
image and `exclude: [docs]`), `assets/images/og.png`, resized `assets/images/avatar*.jpg`
(item 14).

**Batch B · home.** Items 2, 3, 4, 18, 17 (a) (b) (c), and the home half of 1 (the query in
`index.md`).
Files: `index.md`, `_config.yml` (`hero`, `focus_areas` only), new
`_includes/hero-instrument.html`, `assets/css/main.scss` (Hero, Focus cards, Contact band),
`assets/js/main.js` (`initTenure` and a new `initHero`). Depends on C for the compact project
card and on D for the feature post card; until those land it renders the existing includes.

**Batch C · work.** Items 9, 19 (project card), 12 (project half), 11 (a) (b) for
`project.html`, and the front-matter half of 1.
Files: `_includes/project-card.html`, `_layouts/project.html`, `projects/index.html`,
`_projects/*.md`, `assets/css/main.scss` (Cards: project card, spec rows, lab note, AI
disclosure), new `assets/images/projects/`.

**Batch D · writing.** Items 7, 8, 20, 21, 19 (post card), 12 (post half), 11 (a) for
`post.html`.
Files: `blog/index.html`, `_includes/post-card.html`, `_includes/topic-nav.html`,
`_includes/writing-toolbar.html`, `_includes/writing-topic.html`, `_includes/post-archive.html`,
`_layouts/post.html`, `_posts/2026-09-08-…md` (front matter only: `card_image`, `math`),
`tools/gen_sketch.py` (stacked variant), `assets/css/main.scss` (Cards: post card and tags;
Writing; Sketches; `.post-content`), `assets/js/main.js` (`initWritingFilters`, a small scroll-cue
function).

**Batch E · about, resources, small pages.** Items 13, 15, 23 (Publications and 404 content).
Files: `about/index.md`, `resources/index.html`, `publications/index.md`, `404.md`,
`assets/css/main.scss` (About page, Feature bands), new `assets/images/resources/`, and a
`resources:` list in `_config.yml` (new key, no overlap with B's keys).

Overlaps to watch: `_config.yml` is touched by A, B and E, each in a different key;
`assets/js/main.js` by A, B and D, each in a different function; `_layouts/post.html` and
`_layouts/project.html` share the `.post-header` CSS, which A owns.

**Needs the owner, not an engineer:**

- Which projects are featured on home, and whether more sanitised real-work case studies can be
  written (items 1, 9). This is the decision with the most effect on the site's credibility.
- Wording of the hero credential row, the shortened blurb and the one-sentence focus areas
  (items 2, 3, 18); the About bio edit and whether a CV PDF is published (item 15).
- What the hero readout depicts, and whether the current photo stays (item 4).
- App screenshots for FocusFriction and Nothing Widgets; whether the credit project's metrics
  can sit on a card (item 9). Screenshots of ML Atlas and SQL Atlas, light and dark, and the
  correct SQL Atlas problem count (item 13).
- Whether empty writing topics are shown at all (item 7); keep or delete Publications (item 23).
- Whether one line pointing to the open resources may appear on home (Direction, home page).
- Approval of the share-card design (item 14).

## Not captured

- Motion itself. Durations, easings and keyframes come from `main.scss` and `main.js`; the theme
  circle, reveal timing and hover transitions were not watched running.
- Hover and focus states other than one project-card hover; keyboard focus order; the Writing
  filters in use (search typed, a chip active, the "nothing matches" state); the sticky year
  heading while scrolling.
- Tablet widths (between 720 and 900 px, where the hero collapses to one column but the desktop
  nav is still shown) and anything wider than 1440 px.
- The first project and post pages with JavaScript off (only home was checked; the mechanism is
  the same wherever `.reveal` is used: home, Work, Resources).
- Real devices: iOS Safari's bar behaviour, font loading on a slow connection, and how link
  previews actually render in LinkedIn or Slack (the missing `og:image` was read from the built
  HTML, not seen in an unfurl).
- The live ML Atlas and SQL Atlas sites themselves, which are outside this pass; the "107
  problems" figure comes from the SQL Atlas repository's own docs, not from a count made here.
- Dark mode at 1280 px (not in the capture plan), and the 1280 px shots were used only to
  confirm the hero behaves as at 1440 px.
