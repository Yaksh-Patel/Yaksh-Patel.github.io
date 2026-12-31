// Takes the README's pictures of the site, light and dark, wide and phone.
//
//   bundle exec jekyll build -d /tmp/site
//   node tools/readme_images.mjs /tmp/site <folder whose node_modules has puppeteer-core>
//
// Needs Node 20.11 or later. Uses the installed Google Chrome. Writes docs/img/<name>[-phone]-<theme>.webp.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const [site, deps] = process.argv.slice(2);
if (!site || !deps) { console.error('usage: node tools/readme_images.mjs <built-site> <deps-folder>'); process.exit(1); }
const require = createRequire(path.resolve(deps) + '/');
const { default: puppeteer } = await import(require.resolve('puppeteer-core'));
const out = path.join(import.meta.dirname, '..', 'docs', 'img');
fs.mkdirSync(out, { recursive: true });

const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const server = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split('?')[0]));
  if (p.endsWith('/')) p += 'index.html';
  fs.readFile(p, (e, b) => {
    r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
    r.end(e ? '' : b);
  });
}).listen(0, '127.0.0.1');
await new Promise((k) => server.on('listening', k));
const base = 'http://127.0.0.1:' + server.address().port;

const wide = { width: 1000, height: 690, deviceScaleFactor: 1.44 };
const small = { width: 390, height: 460, deviceScaleFactor: 2 };

// `at` is the element to bring under the header; `gap` is the space above it.
// Only a finished post: the home, Work and Writing pages change too often for a picture.
const post = '/blog/2026/12/28/ds-pipeline-01-the-map/';
const shots = [
  { name: 'post', url: post, view: wide, at: '.sketch', gap: 76 },
  { name: 'post-phone', url: post, view: small, at: '.sketch', gap: 70 },
  { name: 'phone', url: post, view: { ...small, height: 844 } },
];

const browser = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new' });
const jobs = shots.flatMap((s) => ['light', 'dark'].map((theme) => ({ ...s, theme })));
async function run() {
  for (let s; (s = jobs.shift());) {
    // Its own context: tabs of one context share localStorage, and so the theme.
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    await page.setViewport(s.view);
    await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: s.theme }, { name: 'prefers-reduced-motion', value: 'reduce' }]);
    await page.evaluateOnNewDocument((t) => localStorage.setItem('yaksh-theme', t), s.theme);
    await page.goto(base + s.url, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    if (s.at) {
      await page.evaluate((at, gap) => {
        const e = document.querySelector(at);
        if (!e) throw new Error('not on the page: ' + at);
        scrollTo({ top: e.getBoundingClientRect().top + scrollY - gap, behavior: 'instant' });
      }, s.at, s.gap);
    }
    // Lazy pictures: give them time to start, then wait for those on screen.
    await new Promise((k) => setTimeout(k, 500));
    await page.waitForFunction(() => [...document.images].every((i) => {
      const r = i.getBoundingClientRect();
      return !r.width || r.bottom < 0 || r.top > innerHeight || (i.complete && i.naturalWidth);
    }), { timeout: 15000 });
    await page.screenshot({ path: path.join(out, `${s.name}-${s.theme}.webp`), type: 'webp', quality: 88 });
    await context.close();
  }
}
await Promise.all([run(), run(), run()]);
await browser.close();
server.close();
