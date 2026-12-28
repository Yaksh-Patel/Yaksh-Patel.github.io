---
layout: default
# No `title:` on purpose. jekyll-seo-tag falls back to the site title, which
# makes it append site.tagline — so the tab reads "Yaksh Patel | Data Science,
# Machine Learning & Risk" rather than "Home | Yaksh Patel".
full_bleed: true
---

<!-- ===== HERO ===== -->
{%- comment -%}
  Left: headline, credential row, blurb, buttons. Right (>= 900px): the
  instrument card, portrait beside the name over a small readout. Under 900px
  the card drops below the buttons and the portrait becomes a 56px avatar
  inline with the name at the top. Every word comes from _config.yml -> hero.

  Entrance motion is CSS only and gated on html.js + no reduced motion, so
  without JavaScript (or with it broken) everything is simply there. Each
  animated piece carries --hd, its delay step (70ms apart).
{%- endcomment -%}
<section class="hero hero--home">
  <div class="wrap">
    <div class="hero-grid">
      <div class="hero-copy">
        <div class="hero-id hero-enter" style="--hd:0">
          {% if site.author.avatar %}
          <img class="hero-id-img" src="{{ '/assets/images/avatar-352.jpg' | relative_url }}" alt="{{ site.author.name }}" width="56" height="56" />
          {% endif %}
          <div>
            <p class="hero-id-name">{{ site.author.name }}</p>
            <p class="hero-id-role">{{ site.author.role }}</p>
          </div>
        </div>

        {%- assign hero_eyebrow = site.hero.eyebrow | default: "" | strip -%}
        {% if hero_eyebrow != "" %}
        <span class="eyebrow hero-eyebrow hero-enter" style="--hd:0">{{ hero_eyebrow }}</span>
        {% endif %}

        <h1 class="hero-title">
          <span class="hero-line hero-enter" style="--hd:1">{{ site.hero.headline_lead }}</span>
          <span class="hero-line hero-enter" style="--hd:2"><span class="accent">{{ site.hero.headline_accent }}</span></span>
        </h1>

        {%- comment -%}
          Tenure, counted from site.career and rounded down to the nearest half
          year, so it reads 3 · 3.5 · 4 · 4.5 as time passes rather than needing
          an edit. Rendered here at build time; main.js recomputes it on load
          (counting up from 0) so the number is right even between deploys.
        {%- endcomment -%}
        {%- assign now_y = 'now' | date: "%Y" | plus: 0 -%}
        {%- assign now_m = 'now' | date: "%-m" | plus: 0 -%}
        {%- assign months = now_y | minus: site.career.start_year | times: 12 | plus: now_m | minus: site.career.start_month -%}
        {%- assign halves = months | divided_by: 6 -%}
        {%- assign whole  = halves | divided_by: 2 -%}
        {%- assign half   = halves | modulo: 2 -%}
        <dl class="hero-creds hero-enter" style="--hd:3">
          {% for cred in site.hero.credentials %}
          <div class="cred">
            <dt>{{ cred.label }}</dt>
            <dd>{{ cred.value }}</dd>
          </div>
          {% endfor %}
          <div class="cred cred--tenure">
            <dt>{{ site.hero.tenure_label }}</dt>
            <dd><span class="tenure-num"
                      data-tenure
                      data-start-year="{{ site.career.start_year }}"
                      data-start-month="{{ site.career.start_month }}">{{ whole }}{% if half == 1 %}.5{% endif %}+</span> {{ site.hero.tenure_suffix }}</dd>
          </div>
        </dl>

        <p class="hero-blurb hero-enter" style="--hd:4">
          {{ site.hero.blurb | strip }}
          {%- assign blurb_more = site.hero.blurb_more | default: "" | strip -%}
          {% if blurb_more != "" %} <span class="hero-more">{{ blurb_more }}</span>{% endif %}
        </p>

        <div class="hero-actions hero-enter" style="--hd:5">
          <a class="btn btn--primary" href="{{ '/projects/' | relative_url }}">
            See the work <svg aria-hidden="true"><use href="#i-arrow"/></svg>
          </a>
          {% include social-links.html %}
        </div>
      </div>

      <div class="hero-card hero-enter" style="--hd:2">
        <div class="hero-card-id">
          {% if site.author.avatar %}
          <img class="hero-card-img" src="{{ '/assets/images/avatar-352.jpg' | relative_url }}" alt="{{ site.author.name }}" width="96" height="113" fetchpriority="high" />
          {% endif %}
          <div>
            <p class="hero-card-name">{{ site.author.name }}</p>
            <p class="hero-card-role">{{ site.author.role }}</p>
            <p class="hero-card-loc">{{ site.author.location }}</p>
          </div>
        </div>
        {% include hero-instrument.html %}
      </div>
    </div>
  </div>
</section>

<!-- ===== SELECTED WORK ===== -->
{%- comment -%}
  Proof before claims: featured projects (front matter `featured: true`,
  ordered by `weight`, lowest first) as full cards, then everything else that
  is AI-built as one compact AI Lab line. On /projects/ the full split stays.
{%- endcomment -%}
{%- assign featured_projects = site.projects | where: "featured", true | sort: "weight" -%}
{%- assign lab_projects = site.projects | where: "ai_assisted", true | where_exp: "p", "p.featured != true" | sort: "weight" -%}
{% if featured_projects.size > 0 or lab_projects.size > 0 %}
<section class="section">
  <div class="wrap">
    <div class="sec-head reveal">
      <span class="sec-index">01</span>
      <h2>Selected work</h2>
      <span class="sec-line"></span>
      <a class="sec-more" href="{{ '/projects/' | relative_url }}">All work →</a>
    </div>

    {% if featured_projects.size > 0 %}
    <div class="card-list">
      {% for project in featured_projects %}
        <div class="reveal">{% include project-card.html project=project %}</div>
      {% endfor %}
    </div>
    {% endif %}

    {% if lab_projects.size > 0 %}
    <p class="lab-row reveal">
      <span class="lab-row-label">AI Lab</span>
      <span class="lab-row-items">
        {%- for project in lab_projects -%}
          {% unless forloop.first %}<span class="lab-row-sep" aria-hidden="true"> · </span>{% endunless %}<a href="{{ project.url | relative_url }}">{{ project.title }}</a>
        {%- endfor -%}
      </span>
      <a class="lab-row-more" href="{{ '/projects/' | relative_url }}" aria-label="All AI Lab projects">→</a>
    </p>
    {% endif %}
  </div>
</section>
{% endif %}

<!-- ===== FOCUS ===== -->
{% if site.focus_areas.size > 0 %}
<section class="section">
  <div class="wrap">
    <div class="sec-head reveal">
      <span class="sec-index">02</span>
      <h2>What I work on</h2>
      <span class="sec-line"></span>
    </div>

    <div class="focus-strip reveal">
      {% for area in site.focus_areas %}
      {%- assign f_label = area.link_label | default: "" | strip -%}
      {%- assign f_url = area.link_url | default: "" | strip -%}
      <div class="focus-item">
        <h3>{{ area.title }}</h3>
        <p>{{ area.body }}</p>
        {% if f_label != "" and f_url != "" %}
        <a class="focus-link" href="{{ f_url | relative_url }}">{{ f_label }} <span aria-hidden="true">→</span></a>
        {% endif %}
      </div>
      {% endfor %}
    </div>
  </div>
</section>
{% endif %}

<!-- ===== WRITING ===== -->
{%- assign lead_posts = site.posts | where_exp: "p", "p.series_child != true" -%}
{% if lead_posts.size > 0 %}
<section class="section">
  <div class="wrap">
    <div class="sec-head reveal">
      <span class="sec-index">03</span>
      <h2>Writing</h2>
      <span class="sec-line"></span>
      <a class="sec-more" href="{{ '/blog/' | relative_url }}">All posts →</a>
    </div>

    {%- comment -%}
      The range of the reading, stated up front. No counts here on purpose:
      the homepage is not the place to advertise which shelves are still
      empty — /blog/ carries the counts. Topics with no posts yet show as
      plain labels, not links to an empty page.
    {%- endcomment -%}
    {% if site.topics.size > 0 %}
    <div class="chip-set chip-set--lead reveal">
      {% for topic in site.topics %}
      {%- assign topic_posts = site.categories[topic.slug] | default: empty -%}
      {%- if topic_posts.size > 0 %}
      <a class="chip-btn" href="{{ '/blog/topics/' | append: topic.slug | append: '/' | relative_url }}">{{ topic.label }}</a>
      {%- else %}
      <span class="chip-btn chip-btn--quiet">{{ topic.label }}</span>
      {%- endif %}
      {% endfor %}
    </div>
    {% endif %}

    <div class="card-list">
      {% for post in lead_posts limit:3 %}
        <div class="reveal">{% include post-card.html post=post %}</div>
      {% endfor %}
    </div>
  </div>
</section>
{% endif %}

<!-- ===== CONTACT ===== -->
<section class="section section--tight">
  <div class="wrap">
    <div class="contact-band reveal">
      <span class="eyebrow">Get in touch</span>
      <h2>Building something that has to work in production?</h2>
      <p>I'm always happy to talk through ML systems, decision modelling, or where AI tooling actually helps.</p>
      {%- comment -%}
        Email leads here: GitHub is not a way to get in touch. Written out
        rather than via social-links.html so the order and emphasis can differ.
      {%- endcomment -%}
      <div class="contact-actions">
        {% if site.author.email %}
        <a class="btn btn--primary" href="mailto:{{ site.author.email }}">
          <svg aria-hidden="true"><use href="#i-mail"/></svg> Email
        </a>
        {% endif %}
        {% if site.author.linkedin %}
        <a class="btn" href="https://linkedin.com/in/{{ site.author.linkedin }}" target="_blank" rel="noopener">
          <svg aria-hidden="true"><use href="#i-linkedin"/></svg> LinkedIn
        </a>
        {% endif %}
        {% if site.author.github %}
        <a class="btn" href="https://github.com/{{ site.author.github }}" target="_blank" rel="noopener">
          <svg aria-hidden="true"><use href="#i-github"/></svg> GitHub
        </a>
        {% endif %}
      </div>
    </div>
  </div>
</section>
