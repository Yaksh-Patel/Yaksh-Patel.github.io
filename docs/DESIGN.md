# Design tokens

[Back to the README](../README.md)

Everything visual comes from custom properties defined twice at the top of `main.scss` —
once on `:root` for light, once on `[data-theme="dark"]`. **Change a color there, not in a
rule.** Any new color needs a value in both blocks or dark mode breaks.

```scss
--accent          /* signal teal: links, active nav, indices, primary buttons */
--text / --text-muted / --text-faint    /* three-step hierarchy, use all three */
--surface / --surface-2 / --bg / --bg-alt
--border / --border-soft                /* hairlines; --border-soft is the quieter one */
--font-display / --font-body / --font-mono
```

Mono is metadata only — labels, indices, dates, tags. Never body copy.
