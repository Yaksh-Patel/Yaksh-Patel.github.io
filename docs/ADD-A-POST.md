# Add a post

[Back to the README](../README.md)

A post is one Markdown file in `_posts/`. Once it is there, the Writing page, the home page, search,
the topic buttons and the topic pages pick it up by themselves.

Want a model to copy? [`_posts/2024-01-15-getting-started.md`](../_posts/2024-01-15-getting-started.md)
is an unpublished template with code, math, a table, a quote and a picture in it.

## 1. Create the file

Name it with the date, then words joined by hyphens:

```
_posts/2027-01-02-my-first-note.md
```

The name becomes the web address: `/blog/2027/01/02/my-first-note/`. So choose it well, and **don't
rename it after publishing**, or old links to the post will break.

## 2. Put this at the top

```yaml
---
title: "My first note"
date: 2027-01-02
categories: [psychology]
tags: [attention, habits]
read_time: 4
excerpt: "One or two sentences for the card. Search looks here too."
---
```

| Line | What it does | Needed? |
|---|---|---|
| `title` | The heading, and the title on the card | Yes |
| `date` | The same date as in the file name | Yes |
| `categories` | The topic: `ml-systems`, `statistics`, `mathematics`, `psychology` or `philosophy`, spelled exactly like that | Yes |
| `excerpt` | The text on the card | Yes |
| `tags` | Small labels on the card, as many as you like. The card shows the first four | No |
| `read_time` | Minutes to read | No |
| `math: true` | Turns on formulas | Only with math |
| `contents: true` | Adds an "On this page" list. Good for long posts | No |
| `published: false` | Keeps the post off the site while you work on it | Only for a draft |

Don't add `layout`; posts get it by themselves.

**More than one topic is fine.** A post listing `[statistics, philosophy]` shows up under both. A topic
that isn't in the list above still shows as a plain grey label, but it gets no page and no button. To
make a new topic, see [Adding a topic](WRITING.md#adding-a-topic).

## 3. Write the post

Leave an empty line after the second `---`, then write in Markdown:

```markdown
An opening paragraph, with **bold**, *italics* and a [link](https://example.com).

## A heading

- a list item
- another one

| Model | Error (min) |
|---|---|
| Simple | 5.3 |
| Better | 4.1 |
```

- **Picture:** save it in `assets/images/`, then write `![What it shows](/assets/images/my-picture.png)`.
- **Formula:** add `math: true` at the top, then write `$$ y = mx + c $$`.
- **Prices:** in a post with `math: true`, put amounts in backticks, like `` `$5` ``. Otherwise two dollar
  signs in a paragraph turn the words between them into a formula.

Hand-drawn sketches, series in several parts and the finer points of math are in
[The Writing section](WRITING.md).

## 4. Publish it

Two ways. Use whichever is easier.

**In the browser.** Open the repo on GitHub, open the `_posts` folder, then **Add file → Create new
file**. Type the file name, paste the post and press **Commit changes**. To add a picture, open
`assets/images` and use **Add file → Upload files**.

**On your computer.** Save the file, then run this in the site's folder:

```bash
git pull
git add _posts/2027-01-02-my-first-note.md
git commit -m "New post: my first note"
git push
```

If there is a picture, add it to the `git add` line too.

The post is live a few minutes later. To look at it before you publish, see
[Look before you publish](EDITING.md#look-before-you-publish).

## If it doesn't show up

| Check | Why |
|---|---|
| Is the date in the future? | The site leaves the post out. It appears with the next push after that date |
| Is `published: false` still there? | Remove the line |
| Is the file name right? | It needs the full date, hyphens and `.md` |
| Is the top block right? | Keep both `---` lines, and put quotes around the title and the excerpt |
| Did the build fail? | On GitHub, open the **Actions** tab. A red cross means the site didn't update; open it to read why |

## Change or remove a post

**To change one,** edit its file and publish it the same way. In the browser, open the file and press the
pencil.

**To remove one,** add `published: false` at the top. That takes it off the site and keeps the file.
