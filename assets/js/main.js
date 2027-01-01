/* ============================================================
   main.js — theme, nav, reveal-on-scroll, writing filters
   ============================================================ */

(function () {
  'use strict';

  var THEME_KEY = 'yaksh-theme';
  var root = document.documentElement;

  /* ---- Smooth scrolling -------------------------------------------------
     Only after load, so opening a page at a #section jumps straight there. */
  function smoothOn() {
    setTimeout(function () { root.classList.add('smooth-scroll'); }, 300);
  }
  if (document.readyState === 'complete') smoothOn();
  else window.addEventListener('load', smoothOn);

  /* ---- Theme ----------------------------------------------------------
     The initial theme is set by an inline script in <head> to avoid a
     flash of the wrong palette. This handles the toggle and keeps its
     label in sync; the sun and moon icons swap by CSS from data-theme.

     The new theme grows as a circle from the toggle: a view transition
     whose new snapshot is clipped by an expanding circle. Instant under
     reduced motion or where startViewTransition is missing. While it runs,
     .theme-switching turns off the colour transitions, which would
     otherwise fade the colours a second time inside the circle. */
  function syncLabel() {
    var btn = document.getElementById('themeToggle');
    if (!btn) return;
    var dark = root.getAttribute('data-theme') === 'dark';
    btn.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
  }

  var themeTransition = null;

  function switchTheme(btn) {
    var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    function commit() {
      root.setAttribute('data-theme', next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
      syncLabel();
    }

    var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced || !document.startViewTransition) { commit(); return; }

    var box = btn.getBoundingClientRect();
    var x = box.left + box.width / 2;
    var y = box.top + box.height / 2;
    var r = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));

    root.classList.add('theme-switching');
    var t = themeTransition = document.startViewTransition(commit);
    t.ready.then(function () {
      root.animate(
        { clipPath: ['circle(0px at ' + x + 'px ' + y + 'px)', 'circle(' + r + 'px at ' + x + 'px ' + y + 'px)'] },
        { duration: 480, easing: 'cubic-bezier(.22, .61, .36, 1)', pseudoElement: '::view-transition-new(root)' }
      );
    }).catch(function () { /* a skipped transition still commits the change */ });
    function done() {
      if (themeTransition !== t) return;
      themeTransition = null;
      root.classList.remove('theme-switching');
    }
    t.finished.then(done, done);
  }

  function initTheme() {
    syncLabel();
    var btn = document.getElementById('themeToggle');
    if (!btn) return;
    btn.addEventListener('click', function () { switchTheme(btn); });
  }

  /* ---- Mobile nav ----------------------------------------------------
     The button swaps to a close icon and label while the menu is open (CSS
     keys the icon off aria-expanded). Closes on outside click, Escape (focus
     goes back to the button), choosing a link, or growing past the phone
     breakpoint. */
  function initNav() {
    var burger = document.getElementById('hamburger');
    var nav = document.getElementById('mobileNav');
    if (!burger || !nav) return;

    function setOpen(open) {
      nav.classList.toggle('open', open);
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    }
    function isOpen() { return nav.classList.contains('open'); }

    burger.addEventListener('click', function (e) {
      e.stopPropagation();
      setOpen(!isOpen());
    });

    nav.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) setOpen(false);
    });

    document.addEventListener('click', function (e) {
      if (isOpen() && !burger.contains(e.target) && !nav.contains(e.target)) setOpen(false);
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && isOpen()) {
        setOpen(false);
        burger.focus();
      }
    });

    var wide = window.matchMedia('(min-width: 721px)');
    var onWide = function () { if (wide.matches) setOpen(false); };
    if (wide.addEventListener) wide.addEventListener('change', onWide);
    else if (wide.addListener) wide.addListener(onWide);
  }

  /* ---- Header hairline appears once scrolled ------------------------- */
  function initHeader() {
    var header = document.getElementById('siteHeader');
    if (!header) return;
    var onScroll = function () {
      header.classList.toggle('is-stuck', window.scrollY > 8);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* ---- Reveal on scroll ---------------------------------------------
     .reveal blocks fade up as they enter the viewport. CSS hides them only
     under html.js, so they are visible without JavaScript; adding
     .reveal-ready tells the head script that this ran (otherwise it drops
     .js after 2.5s).

     Stagger, 60ms a step via --i, with no template changes needed:
       - a .reveal that is a grid or list (REVEAL_GROUPS, or data-stagger)
         becomes .reveal-group and its children get --i = 0, 1, 2 ...;
       - .reveal blocks that enter the viewport in the same observer callback
         get --i in the order they arrived, so a row of cards ripples while a
         card scrolled into view on its own does not wait.
     A --i set in the markup is left alone. Once the entrance has played the
     block gets .reveal-done, which retires the reveal rules so the element's
     own hover transitions and transforms apply again. */
  var REVEAL_GROUPS = '.focus-grid, .topic-grid, .feature-stack, .skill-groups, .chip-set, [data-stagger]';
  var REVEAL_MS = 420, STEP_MS = 60, MAX_STEP = 6;

  function hasOwnIndex(el) {
    return el.style.getPropertyValue('--i') !== '';
  }

  function initReveal() {
    var items = Array.prototype.slice.call(document.querySelectorAll('.reveal'));
    root.classList.add('reveal-ready');
    if (!items.length) return;

    items.forEach(function (el) {
      if (!el.matches(REVEAL_GROUPS)) return;
      el.classList.add('reveal-group');
      Array.prototype.forEach.call(el.children, function (child, i) {
        if (!hasOwnIndex(child)) child.style.setProperty('--i', i);
      });
    });

    var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced || !('IntersectionObserver' in window)) {
      items.forEach(function (el) { el.classList.add('is-visible', 'reveal-done'); });
      return;
    }

    function show(el, step) {
      var group = el.classList.contains('reveal-group');
      if (!group && !hasOwnIndex(el)) el.style.setProperty('--i', step);
      el.classList.add('is-visible');
      var last = group ? el.children.length - 1 : parseInt(el.style.getPropertyValue('--i'), 10) || 0;
      setTimeout(function () { el.classList.add('reveal-done'); },
        REVEAL_MS + Math.min(last, MAX_STEP) * STEP_MS + 120);
    }

    var obs = new IntersectionObserver(function (entries) {
      var step = 0;
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        show(entry.target, step++);
        obs.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    items.forEach(function (el) { obs.observe(el); });

    /* Safety net: whatever should have been seen by now (in or above the
       viewport) but was not revealed, show. Blocks further down still wait
       for the scroll. */
    setTimeout(function () {
      items.forEach(function (el) {
        if (el.classList.contains('is-visible')) return;
        if (el.getBoundingClientRect().top < window.innerHeight) {
          obs.unobserve(el);
          show(el, 0);
        }
      });
    }, 2500);
  }

  /* ---- Writing filters: search + topic + year -------------------------
     One pass over the cards for all three filters. Everything the filter
     needs is already on each card as a data- attribute (see
     _includes/post-card.html), so this never touches the DOM to read text,
     and the state round-trips through the query string so a filtered view
     can be linked or reloaded. */
  function initWritingFilters() {
    var bar = document.getElementById('writingFilters');
    var archive = document.getElementById('writingArchive');
    if (!bar || !archive) return;

    var input = document.getElementById('writingSearch');
    var count = document.getElementById('writingCount');
    var empty = document.getElementById('writingEmpty');
    var cards = Array.prototype.slice.call(archive.querySelectorAll('.post-card'));
    var partsBox = document.getElementById('writingParts');
    var parts = partsBox ? Array.prototype.slice.call(partsBox.querySelectorAll('li')) : [];
    var yearGroups = Array.prototype.slice.call(archive.querySelectorAll('.archive-year'));
    var topicChips = Array.prototype.slice.call(bar.querySelectorAll('[data-topic]'));
    var yearChips = Array.prototype.slice.call(bar.querySelectorAll('[data-year]'));

    var state = { q: '', topic: '', year: '' };

    function matches(card) {
      if (state.topic) {
        /* Pad both sides so "ml" cannot match inside "ml-systems". */
        var topics = ' ' + (card.getAttribute('data-topics') || '') + ' ';
        if (topics.indexOf(' ' + state.topic + ' ') === -1) return false;
      }
      if (state.year && card.getAttribute('data-year') !== state.year) return false;
      /* Every word has to start a word in the text: "rag" finds RAG, not "average". */
      return hasWords(card.getAttribute('data-text') || '');
    }

    function inTitle(row) { return hasWords(row.querySelector('a').textContent.toLowerCase()); }

    function hasWords(text) {
      return state.q.split(/\s+/).every(function (word) {
        var at = word ? text.indexOf(word) : 0;
        while (at > 0 && /[a-z0-9]/.test(text.charAt(at - 1)) && /^[a-z0-9]/.test(word)) at = text.indexOf(word, at + 1);
        return at !== -1;
      });
    }

    function markChips(chips, key) {
      chips.forEach(function (chip) {
        var active = (chip.getAttribute('data-' + key) || '') === state[key];
        chip.classList.toggle('is-active', active);
        chip.setAttribute('aria-pressed', String(active));
      });
    }

    function syncUrl() {
      if (!window.history || !window.history.replaceState) return;
      var params = new URLSearchParams();
      if (state.topic) params.set('topic', state.topic);
      if (state.year) params.set('year', state.year);
      if (state.q) params.set('search', state.q);
      var query = params.toString();
      history.replaceState(null, '', window.location.pathname + (query ? '?' + query : '') + window.location.hash);
    }

    function apply() {
      var visible = 0;
      cards.forEach(function (card) {
        var ok = matches(card);
        card.hidden = !ok;
        if (ok) visible++;
      });

      /* Parts of a series have no card, so they show only as search results. */
      var found = 0;
      parts.forEach(function (row) {
        var ok = !!state.q && matches(row);
        row.hidden = !ok;
        if (ok) found++;
      });
      /* Reading order, with the parts that have the words in their title first. */
      if (found) {
        parts.filter(inTitle).concat(parts.filter(function (row) { return !inTitle(row); }))
          .forEach(function (row) { row.parentNode.appendChild(row); });
      }
      if (partsBox) partsBox.hidden = !found;

      /* A year heading with nothing left under it is just noise. */
      yearGroups.forEach(function (group) {
        group.hidden = !group.querySelector('.post-card:not([hidden])');
      });

      if (empty) empty.hidden = visible + found !== 0;
      if (count) {
        count.textContent = state.q ? (visible + found) + ' found'
          : visible === cards.length ? ''
          : visible + ' of ' + cards.length + ' shown';
      }

      markChips(topicChips, 'topic');
      markChips(yearChips, 'year');
      syncUrl();
    }

    function pick(key, value) {
      /* Clicking the chip that is already on means "drop this filter". */
      state[key] = state[key] === value ? '' : value;
      apply();
    }

    topicChips.forEach(function (chip) {
      chip.addEventListener('click', function () { pick('topic', chip.getAttribute('data-topic')); });
    });
    yearChips.forEach(function (chip) {
      chip.addEventListener('click', function () { pick('year', chip.getAttribute('data-year')); });
    });

    if (input) {
      input.addEventListener('input', function () {
        state.q = input.value.trim().toLowerCase();
        apply();
      });
    }

    document.addEventListener('click', function (e) {
      var reset = e.target.closest && e.target.closest('[data-filter-reset]');
      if (!reset) return;
      state = { q: '', topic: '', year: '' };
      if (input) input.value = '';
      apply();
    });

    var params = new URLSearchParams(window.location.search);
    state.topic = params.get('topic') || '';
    state.year = params.get('year') || '';
    state.q = (params.get('search') || '').trim().toLowerCase();
    if (input && state.q) input.value = params.get('search');

    /* A topic or year in the URL that no chip offers would filter everything
       away with no way back, so drop it. */
    function offered(chips, key, value) {
      return !value || chips.some(function (c) { return c.getAttribute('data-' + key) === value; });
    }
    if (!offered(topicChips, 'topic', state.topic)) state.topic = '';
    if (!offered(yearChips, 'year', state.year)) state.year = '';

    apply();
  }

  /* ---- Hero entrance --------------------------------------------------
     The entrance itself is CSS (Hero block of main.scss), gated on html.js
     and on motion being allowed, so nothing here can leave content hidden.
     This only cancels it when the page was opened in a background tab: by
     the time anyone looks, a half-played or replayed entrance is noise. */
  function heroShouldAnimate() {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
    if (document.visibilityState && document.visibilityState !== 'visible') return false;
    return true;
  }

  function initHero() {
    var hero = document.querySelector('.hero--home');
    if (!hero) return;
    if (!heroShouldAnimate()) hero.classList.add('hero-static');
  }

  /* ---- Scroll cue on wide sketches and code ----------------------------
     A sketch keeps a minimum width on phones and a code block keeps its
     lines, so both scroll sideways inside their frame -- with nothing to say
     so. Each frame gets a wrapper whose right-edge fade shows while there is
     more to the right, and, on touch / narrow screens, a "swipe" hint under
     it until the reader scrolls one (remembered for the session). Scrollable
     frames also become focusable regions, so arrow keys can scroll them. */
  var SWIPED_KEY = 'yaksh-swiped';

  function initScrollCues() {
    var frames = document.querySelectorAll('.sketch-frame, .table-frame, .post-content pre');
    if (!frames.length) return;

    var swiped = false;
    try { swiped = sessionStorage.getItem(SWIPED_KEY) === '1'; } catch (e) {}

    var cues = [];
    Array.prototype.forEach.call(frames, function (el) {
      var isSketch = el.classList.contains('sketch-frame');
      var isTable = el.classList.contains('table-frame');
      var wrap = document.createElement('div');
      wrap.className = 'scroll-cue' + (isSketch ? ' scroll-cue--sketch' : isTable ? ' scroll-cue--table' : '');
      el.parentNode.insertBefore(wrap, el);
      wrap.appendChild(el);

      var hint = null;
      if (!swiped) {
        hint = document.createElement('p');
        hint.className = 'scroll-hint';
        hint.setAttribute('aria-hidden', 'true');
        hint.textContent = '\u2190 swipe \u2192';
        wrap.parentNode.insertBefore(hint, wrap.nextSibling);
      }

      /* data-start="0.15" on a sketch-frame: where it starts, as a share of the
         sheet's width, when the left edge isn't the part to see first. */
      var share = isSketch ? parseFloat(el.getAttribute('data-start')) || 0 : 0;
      var touched = false;

      function update() {
        if (isSketch && !el.querySelector('svg')) return;   /* open full screen */
        if (share && !touched) el.scrollLeft = Math.round(share * el.scrollWidth);
        var scrollable = el.scrollWidth > el.clientWidth + 1;
        wrap.classList.toggle('is-scrollable', scrollable);
        wrap.classList.toggle('is-in', el.scrollLeft > 2);
        wrap.classList.toggle('is-end', el.scrollLeft + el.clientWidth >= el.scrollWidth - 2);
        if (scrollable) {
          el.setAttribute('tabindex', '0');
          el.setAttribute('role', 'region');
          el.setAttribute('aria-label', (isSketch ? 'Diagram' : isTable ? 'Table' : 'Code') + ', scrolls sideways');
        } else if (el.getAttribute('role') === 'region') {
          el.removeAttribute('tabindex');
          el.removeAttribute('role');
          el.removeAttribute('aria-label');
        }
      }

      el.addEventListener('scroll', function () {
        var moved = Math.abs(el.scrollLeft - Math.round(share * el.scrollWidth)) > 4;
        if (moved) touched = true;
        update();
        if (moved) {
          try { sessionStorage.setItem(SWIPED_KEY, '1'); } catch (e) {}
          document.querySelectorAll('.scroll-hint').forEach(function (h) {
            h.classList.add('is-done');
            setTimeout(function () { if (h.parentNode) h.parentNode.removeChild(h); }, 340);
          });
        }
      }, { passive: true });

      cues.push(update);
      update();
      if (isSketch) addSketchOpen(el, wrap, hint, update);
    });

    /* Fonts and MathJax can change widths after load. */
    var pending = false;
    function updateAll() {
      if (pending) return;
      pending = true;
      requestAnimationFrame(function () { pending = false; cues.forEach(function (fn) { fn(); }); });
    }
    window.addEventListener('resize', updateAll, { passive: true });
    window.addEventListener('load', updateAll);
  }

  /* ---- A sketch, full screen -------------------------------------------
     While a sketch is wider than its frame (phones), tapping it, or the button
     under it, opens the whole sheet in a dialog: pinch, double-tap or +/- to
     zoom, drag to move, "Turn" for a wide sheet on a phone held upright. The
     SVG itself moves into the dialog and back, because a copy would repeat
     the ids its filters use. */
  var viewer = null;

  function addSketchOpen(frame, wrap, hint, update) {
    var svg = frame.querySelector('svg');
    if (!svg || svg.querySelector('a') || !window.HTMLDialogElement || !HTMLDialogElement.prototype.showModal) return;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'sketch-open';
    btn.textContent = 'Full screen';
    var title = svg.querySelector('title');
    if (title) btn.setAttribute('aria-label', 'Full screen: ' + title.textContent);
    var last = hint || wrap;
    last.parentNode.insertBefore(btn, last.nextSibling);

    function open() {
      viewer = viewer || buildViewer();
      viewer.open(frame, svg, btn, update);
    }
    btn.addEventListener('click', open);
    frame.addEventListener('click', function () {
      if (wrap.classList.contains('is-scrollable')) open();
    });
  }

  function buildViewer() {
    var dialog = document.createElement('dialog');
    dialog.className = 'sketch-view';
    dialog.innerHTML =
      '<div class="sketch-view-bar">' +
        '<button type="button" data-do="turn">Turn</button>' +
        '<button type="button" data-do="out" aria-label="Zoom out">\u2212</button>' +
        '<button type="button" data-do="in" aria-label="Zoom in">+</button>' +
        '<button type="button" data-do="close">Close</button>' +
      '</div>' +
      '<div class="sketch-view-stage" tabindex="0" role="region" aria-label="Diagram"><div class="sketch-view-sheet"></div></div>';
    document.body.appendChild(dialog);
    var stage = dialog.querySelector('.sketch-view-stage');
    var sheet = dialog.querySelector('.sketch-view-sheet');
    var now = null, w = 1, h = 1, zoom = 1, turned = false, upright = true;

    /* CSS pixels per drawing unit when the whole sheet just fits. */
    function fit() {
      return Math.min(stage.clientWidth / (turned ? h : w), stage.clientHeight / (turned ? w : h));
    }
    /* Largest: 1.5 px per unit, about twice the size in the post. */
    function clamp(z) { return Math.max(1, Math.min(z, Math.max(1, 1.5 / fit()))); }

    function layout() {
      zoom = clamp(zoom);
      var k = fit() * zoom;
      sheet.style.width = (turned ? h : w) * k + 'px';
      sheet.style.height = (turned ? w : h) * k + 'px';
      now.svg.style.width = w * k + 'px';
      now.svg.style.height = h * k + 'px';
      now.svg.style.transform = turned ? 'translateX(' + h * k + 'px) rotate(90deg)' : '';
      dialog.querySelector('[data-do="out"]').disabled = zoom <= 1.001;
      dialog.querySelector('[data-do="in"]').disabled = zoom >= clamp(99) - 0.001;
    }

    /* Zoom so that the point under (x, y) stays there. */
    function zoomTo(z, x, y) {
      var a = sheet.getBoundingClientRect();
      var fx = (x - a.left) / a.width, fy = (y - a.top) / a.height;
      zoom = z;
      layout();
      var b = sheet.getBoundingClientRect();
      stage.scrollLeft += b.left + fx * b.width - x;
      stage.scrollTop += b.top + fy * b.height - y;
    }
    function zoomMiddle(z) {
      var r = stage.getBoundingClientRect();
      zoomTo(z, r.left + r.width / 2, r.top + r.height / 2);
    }

    dialog.addEventListener('click', function (e) {
      var b = e.target.closest('[data-do]');
      if (!b) return;
      var what = b.getAttribute('data-do');
      if (what === 'close') dialog.close();
      if (what === 'in') zoomMiddle(zoom * 1.5);
      if (what === 'out') zoomMiddle(zoom / 1.5);
      if (what === 'turn') { turned = !turned; zoom = 1; layout(); }
    });

    var tap = null;
    stage.addEventListener('click', function (e) {
      if (tap && e.timeStamp - tap.t < 320 && Math.abs(e.clientX - tap.x) + Math.abs(e.clientY - tap.y) < 40) {
        zoomTo(zoom > 1.05 ? 1 : 2.4, e.clientX, e.clientY);
        tap = null;
      } else {
        tap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
      }
    });

    /* Pinch: scale the sheet as a picture while the fingers move, and redraw it
       once at the end; redrawing the pen filters every frame is slow. */
    var pinch = null;
    function spread(t) {
      return {
        d: Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY) || 1,
        x: (t[0].clientX + t[1].clientX) / 2,
        y: (t[0].clientY + t[1].clientY) / 2
      };
    }
    stage.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 2) return;
      e.preventDefault();
      var r = sheet.getBoundingClientRect();
      pinch = { from: spread(e.touches), f: 1 };
      pinch.to = pinch.from;
      sheet.style.transformOrigin = (pinch.from.x - r.left) + 'px ' + (pinch.from.y - r.top) + 'px';
      sheet.style.willChange = 'transform';
    }, { passive: false });
    stage.addEventListener('touchmove', function (e) {
      if (!pinch || e.touches.length !== 2) return;
      e.preventDefault();
      pinch.to = spread(e.touches);
      pinch.f = clamp(zoom * pinch.to.d / pinch.from.d) / zoom;
      sheet.style.transform = 'translate(' + (pinch.to.x - pinch.from.x) + 'px,' + (pinch.to.y - pinch.from.y) + 'px) scale(' + pinch.f + ')';
    }, { passive: false });
    function endPinch() {
      if (!pinch) return;
      var p = pinch;
      pinch = null;
      sheet.style.transform = sheet.style.transformOrigin = sheet.style.willChange = '';
      zoomTo(zoom * p.f, p.from.x, p.from.y);
      stage.scrollLeft -= p.to.x - p.from.x;
      stage.scrollTop -= p.to.y - p.from.y;
      tap = null;
    }
    stage.addEventListener('touchend', endPinch);
    stage.addEventListener('touchcancel', endPinch);

    window.addEventListener('resize', function () {
      if (!now) return;
      var up = window.innerHeight >= window.innerWidth;
      if (up !== upright) { upright = up; turned = false; zoom = 1; }
      layout();
    });

    dialog.addEventListener('close', function () {
      if (!now) return;
      now.svg.style.width = now.svg.style.height = now.svg.style.transform = '';
      now.frame.appendChild(now.svg);
      now.frame.style.height = '';
      now.frame.scrollLeft = now.left;
      now.update();
      document.documentElement.classList.remove('sketch-viewing');
      /* Turning the phone meanwhile moves the post; put the sketch back. */
      var off = now.frame.getBoundingClientRect().top - now.top;
      if (Math.abs(off) > 1) window.scrollTo({ top: window.pageYOffset + off, behavior: 'instant' });
      now.btn.focus({ preventScroll: true });
      now = null;
    });

    return {
      open: function (frame, svg, btn, update) {
        var box = svg.viewBox.baseVal;
        now = { frame: frame, svg: svg, btn: btn, update: update, left: frame.scrollLeft, top: frame.getBoundingClientRect().top };
        w = box.width; h = box.height;
        zoom = 1; turned = false; tap = null; pinch = null;
        upright = window.innerHeight >= window.innerWidth;
        frame.style.height = frame.offsetHeight + 'px';
        sheet.appendChild(svg);
        var title = svg.querySelector('title');
        dialog.setAttribute('aria-label', title ? title.textContent : 'Diagram');
        document.documentElement.classList.add('sketch-viewing');
        dialog.showModal();
        layout();
        stage.scrollLeft = stage.scrollTop = 0;
      }
    };
  }

  /* ---- "On this page" -------------------------------------------------
     Long posts (.post-layout--contents) list their h2s twice: in a rail in
     the right margin from 1100px, and behind a Contents button on smaller
     screens. CSS decides which one shows. The section being read is marked
     with aria-current. Escape or a tap outside closes the button's panel, and
     focus goes back to the button. */
  function initContents() {
    var post = document.querySelector('.post-layout--contents');
    var rail = document.getElementById('pageRail');
    if (!post || !rail) return;
    var heads = Array.prototype.filter.call(post.querySelectorAll('.post-content > h2'), function (h) { return h.id; });
    if (heads.length < 3) return;

    function list() {
      var ul = document.createElement('ul');
      ul.className = 'contents-list';
      heads.forEach(function (h) {
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = '#' + h.id;
        a.textContent = h.textContent;
        li.appendChild(a);
        ul.appendChild(li);
      });
      return ul;
    }
    function nav() {
      var n = document.createElement('nav');
      n.setAttribute('aria-label', 'On this page');
      var p = document.createElement('p');
      p.className = 'contents-title';
      p.textContent = 'On this page';
      n.appendChild(p);
      n.appendChild(list());
      return n;
    }

    var railNav = nav();
    rail.appendChild(railNav);

    var dock = document.createElement('div');
    dock.className = 'contents-dock';
    var panel = nav();
    panel.className = 'contents-panel';
    panel.id = 'contentsPanel';
    panel.hidden = true;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'contents-btn';
    btn.textContent = 'Contents';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'contentsPanel');
    /* Button first, so Tab goes from it into the panel; the CSS puts the panel above it. */
    dock.appendChild(btn);
    dock.appendChild(panel);
    post.appendChild(dock);

    var groups = [railNav, panel].map(function (n) {
      return { box: n, links: Array.prototype.slice.call(n.querySelectorAll('a')) };
    });
    var current = -1;

    /* Scroll the list itself, never the page, so the marked line stays in view. */
    function reveal(g) {
      if (current < 0 || !g.box.clientHeight) return;
      var a = g.links[current].getBoundingClientRect();
      var b = g.box.getBoundingClientRect();
      if (a.top < b.top + 30 || a.bottom > b.bottom - 30) {
        g.box.scrollTop += a.top - b.top - b.height / 2;
      }
    }

    function setOpen(open) {
      panel.hidden = !open;
      btn.setAttribute('aria-expanded', String(open));
      if (open) reveal(groups[1]);
    }
    btn.addEventListener('click', function () { setOpen(panel.hidden); });
    panel.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) setOpen(false);
    });
    document.addEventListener('click', function (e) {
      if (!panel.hidden && !dock.contains(e.target)) setOpen(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !panel.hidden) { setOpen(false); btn.focus(); }
    });

    var end = post.querySelector('.page-end');
    function update() {
      var i = -1;
      while (i + 1 < heads.length && heads[i + 1].getBoundingClientRect().top <= 110) i++;
      var past = heads[0].getBoundingClientRect().top < 110;
      var done = end && end.getBoundingClientRect().top < window.innerHeight - 40;
      dock.classList.toggle('is-shown', past && !done);
      if ((!past || done) && !panel.hidden) setOpen(false);
      if (i === current) return;
      groups.forEach(function (g) {
        if (current >= 0) g.links[current].removeAttribute('aria-current');
        if (i >= 0) g.links[i].setAttribute('aria-current', 'true');
      });
      current = i;
      groups.forEach(reveal);
    }
    var pending = false;
    function schedule() {
      if (pending) return;
      pending = true;
      requestAnimationFrame(function () { pending = false; update(); });
    }
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule, { passive: true });
    window.addEventListener('load', schedule);
    update();
  }

  /* ---- Tenure ---------------------------------------------------------
     The hero states years of experience, counted from the start date on the
     element and rounded DOWN to the nearest half year: 3, 3.5, 4, 4.5 ...
     Jekyll already rendered the value at build time, so this only matters
     when the page is served from a build older than the current half-year
     step -- which, on a site that deploys on push, is most of the time.

     In the home hero the number also counts up from 0 in half-year steps
     over 700ms, starting as the credential row lands (its entrance delay).
     Skipped under reduced motion and in background tabs. */
  var TENURE_DELAY = 210;     /* = credential row's --hd (3) x 70ms */
  var TENURE_DURATION = 700;

  function formatHalves(halves) {
    return (halves % 2 === 0 ? String(halves / 2) : (halves / 2).toFixed(1)) + '+';
  }

  function countUp(el, halves) {
    var start = null;
    /* Hold the final width so the row does not reflow as digits change. */
    el.textContent = formatHalves(halves);
    el.style.display = 'inline-block';
    el.style.minWidth = el.getBoundingClientRect().width + 'px';
    el.textContent = formatHalves(0);
    function step(t) {
      if (start === null) start = t;
      var p = Math.min(1, (t - start) / TENURE_DURATION);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = formatHalves(Math.round(eased * halves));
      if (p < 1) requestAnimationFrame(step);
    }
    setTimeout(function () { requestAnimationFrame(step); }, TENURE_DELAY);
  }

  function initTenure() {
    var els = document.querySelectorAll('[data-tenure]');
    if (!els.length) return;

    var now = new Date();
    var animate = heroShouldAnimate() && 'requestAnimationFrame' in window;
    Array.prototype.forEach.call(els, function (el) {
      var y = parseInt(el.getAttribute('data-start-year'), 10);
      var m = parseInt(el.getAttribute('data-start-month'), 10);
      if (!y || !m) return;

      var months = (now.getFullYear() - y) * 12 + (now.getMonth() + 1 - m);
      if (months < 0) months = 0;

      var halves = Math.floor(months / 6);
      if (animate && halves > 0 && el.closest && el.closest('.hero--home')) countUp(el, halves);
      else el.textContent = formatHalves(halves);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    initTheme();
    initNav();
    initHeader();
    initHero();
    initTenure();
    initReveal();
    initWritingFilters();
    initScrollCues();
    initContents();
  });
})();
