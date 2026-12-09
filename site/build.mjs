// Builds the project website from the repo: docs/*.md, demo/answers.md and the catalog file.
// Adapted from my Embedded Journey study-site builder (same look: cream dot paper, black cards, light + dark).
//
//   node build.mjs                 build with base "/" (study theme -> _out, the git-connected site)
//   SITE_THEME=docs node build.mjs clean docs theme for the submission -> _out_docs (see deploy-docs.sh)
//   SITE_BASE=/repo/ node build.mjs build for a sub-path

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import MarkdownIt from 'markdown-it';
import GithubSlugger from 'github-slugger';
import hljs from 'highlight.js/lib/core';
import langBash from 'highlight.js/lib/languages/bash';
import langPython from 'highlight.js/lib/languages/python';
import langJson from 'highlight.js/lib/languages/json';
import langPlain from 'highlight.js/lib/languages/plaintext';

hljs.registerLanguage('bash', langBash);
hljs.registerLanguage('python', langPython);
hljs.registerLanguage('json', langJson);
hljs.registerLanguage('plaintext', langPlain);
hljs.registerAliases(['sh', 'shell', 'console', 'zsh'], { languageName: 'bash' });
hljs.registerAliases(['py'], { languageName: 'python' });
hljs.registerAliases(['text', 'txt', 'plain', 'output', 'log', 'csv'], { languageName: 'plaintext' });

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const THEME = process.env.SITE_THEME === 'docs' ? 'docs' : 'study';
const OUT = path.join(HERE, THEME === 'docs' ? '_out_docs' : '_out');
// Loom links: paste them into site/links.json after recording; the home page shows the video cards only when set.
const LINKS = fs.existsSync(path.join(HERE, 'links.json')) ? JSON.parse(fs.readFileSync(path.join(HERE, 'links.json'), 'utf8')) : {};
const ICONS = path.join(HERE, 'node_modules', 'lucide-static', 'icons');

let BASE = process.env.SITE_BASE || '/';
if (!BASE.startsWith('/')) BASE = '/' + BASE;
if (!BASE.endsWith('/')) BASE += '/';
const REPO = (process.env.SITE_REPO || 'https://github.com/Enoshraju7-prog/datasheet-catalog-agent').replace(/\/$/, '');
const BRANCH = process.env.SITE_BRANCH || 'main';
const SITE_URL = (process.env.SITE_URL
  || (process.env.VERCEL_PROJECT_PRODUCTION_URL ? 'https://' + process.env.VERCEL_PROJECT_PRODUCTION_URL : '')).replace(/\/$/, '');
const SITE_NAME = 'Datasheet → Catalog';
const CATALOG = 'catalog/nvidia_marketplace_catalog.xlsx';
const ENG_SITE = 'https://datasheet-catalog-agent.vercel.app/';  // the full engineering record (study theme)

// The site's pages, in reading order. Each markdown file is written for GitHub first; the site only re-dresses it.
const NAV = [
  { group: 'Version 2 · what is new', home: ['new-in-v2', 'New since v1'], items: [
    { src: 'docs/11-whats-new-in-v2.md', route: 'whats-new/', icon: 'sparkles', tone: 'amber', short: 'What changed in v2', num: 'V2' },
    { src: 'docs/12-automation-example.md', route: 'automation/', icon: 'package-open', tone: 'mint', short: 'Automation, a real example', num: 'V2' },
  ] },
  { group: 'Demo Pack · for the sales rep', home: ['demo-pack', 'Read before the call'], items: [
    { src: 'docs/01-demo-pack.md', route: 'demo-pack/', icon: 'presentation', tone: 'amber', short: 'Demo Pack' },
    { src: 'demo/answers.md', route: 'demo-queries/', icon: 'message-square-text', tone: 'mint', short: '5 demo queries' },
    { src: 'docs/02-questions-and-assumptions.md', route: 'questions/', icon: 'circle-help', tone: 'lav', short: 'Questions & assumptions' },
  ] },
  { group: 'How it is built', home: ['built', 'For engineers'], items: [
    { src: 'docs/03-architecture.md', route: 'architecture/', icon: 'workflow', tone: 'blue', short: 'Architecture' },
    { src: 'docs/04-pipeline.md', route: 'pipeline/', icon: 'file-cog', tone: 'blue', short: 'The pipeline (no AI)' },
    { src: 'docs/05-catalog-format.md', route: 'catalog-format/', icon: 'sheet', tone: 'mint', short: 'Catalog format' },
    { src: 'docs/06-agent.md', route: 'agent/', icon: 'bot', tone: 'lav', short: 'The agent' },
    { src: 'docs/07-testing-and-findings.md', route: 'findings/', icon: 'flask-conical', tone: 'coral', short: 'Testing & findings' },
    { src: 'docs/08-limits-and-v2.md', route: 'v2/', icon: 'rocket', tone: 'amber', short: 'Limits & v2' },
    { src: 'docs/09-code-tour.md', route: 'code/', icon: 'folder-tree', tone: 'blue', short: 'Code tour' },
  ] },
  { group: 'Design & scale', home: ['scale', 'For engineers'], items: [
    { src: 'docs/10-design-and-automation.md', route: 'design-and-automation/', icon: 'scale', tone: 'mint', short: 'Catalog design & automation' },
  ] },
];
// The submission site (SITE_THEME=docs) is for the sales rep: short pages in site/pack/, plus the questions page.
const NAV_DOCS = [
  { group: 'Getting started', items: [
    { src: 'site/pack/00-introduction.md', route: '', icon: 'book-open', short: 'Introduction' },
    { src: 'site/pack/01-open-the-catalog.md', route: 'open-the-catalog/', icon: 'sheet', short: 'Open the catalog' },
    { src: 'site/pack/02-ask-the-agent.md', route: 'agent/', icon: 'message-circle', short: 'Ask the agent' },
  ] },
  { group: 'The demo call', items: [
    { src: 'site/pack/03-use-cases.md', route: 'use-cases/', icon: 'list-checks', short: 'Use cases' },
    { src: 'site/pack/04-demo-queries.md', route: 'demo-queries/', icon: 'message-square-text', short: 'Demo queries' },
    { src: 'docs/02-questions-and-assumptions.md', route: 'questions/', icon: 'circle-help', short: 'Questions & assumptions' },
  ] },
  { group: 'Can we trust it?', items: [
    { src: 'site/pack/06-accuracy.md', route: 'accuracy/', icon: 'shield-check', short: 'How accurate is it?' },
    { src: 'site/pack/07-limits.md', route: 'limits/', icon: 'triangle-alert', short: 'Limits' },
  ] },
  { group: 'Going further', items: [
    { src: 'site/pack/08-how-it-works.md', route: 'how-it-works/', icon: 'workflow', short: 'How it works' },
    { src: 'site/pack/09-rollout-and-automation.md', route: 'rollout/', icon: 'rocket', short: 'Rollout & automation' },
  ] },
];
if (THEME === 'docs') NAV.splice(0, NAV.length, ...NAV_DOCS);
const ALL = NAV.flatMap((g) => g.items.map((i) => ({ ...i, group: g.group })));
const ROUTE_OF = Object.fromEntries(ALL.map((i) => [i.src, i.route]));

const warnings = [];
const warn = (m) => { warnings.push(m); console.warn('warn:', m); };

// ---------- small helpers ----------
const rel = (...p) => path.join(ROOT, ...p);
const exists = (p) => fs.existsSync(rel(p));
const read = (p) => fs.readFileSync(rel(p), 'utf8').replace(/\r\n/g, '\n');
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const decodeEntities = (s) => s.replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
const stripTags = (html) => decodeEntities(String(html).replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const clip = (s, n) => (s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s);
const url = (route = '') => BASE + route;

const iconCache = new Map();
function icon(name, cls = '') {
  if (!iconCache.has(name)) {
    let file = path.join(ICONS, name + '.svg');
    if (!fs.existsSync(file)) { warn(`icon "${name}" not found`); file = path.join(ICONS, 'file-text.svg'); }
    const svg = fs.readFileSync(file, 'utf8').replace(/<!--[\s\S]*?-->/g, '').replace(/\s+/g, ' ').trim()
      .replace(/ width="24"/, '').replace(/ height="24"/, '').replace(/ class="[^"]*"/, '');
    iconCache.set(name, svg);
  }
  return iconCache.get(name).replace('<svg ', `<svg class="ic${cls ? ' ' + cls : ''}" aria-hidden="true" focusable="false" `);
}

// ---------- markdown ----------
const md = new MarkdownIt({ html: true, linkify: false, typographer: false });

function inlineText(tok) {
  if (!tok || !tok.children) return tok?.content || '';
  return tok.children.map((t) => (t.type === 'text' || t.type === 'code_inline' ? t.content : t.type === 'softbreak' ? ' ' : '')).join('').trim();
}

// GitHub-style heading ids, so links like README.md#some-section keep working on the site.
md.core.ruler.push('gh_heading_ids', (state) => {
  const slugger = new GithubSlugger();
  const toks = state.tokens;
  for (let i = 0; i < toks.length; i++) {
    if (toks[i].type !== 'heading_open') continue;
    const text = inlineText(toks[i + 1]);
    const id = slugger.slug(text);
    toks[i].attrSet('id', id);
    toks[i].meta = { text, id };
  }
});

md.renderer.rules.heading_close = (tokens, idx) => {
  const id = tokens[idx - 2]?.attrGet?.('id');
  const tag = tokens[idx].tag;
  const link = (tag === 'h2' || tag === 'h3') && id ? `<a class="hlink" href="#${esc(id)}" aria-label="Link to this section">#</a>` : '';
  return `${link}</${tag}>\n`;
};

const assetsToCopy = new Set([CATALOG]);

function splitHash(href) {
  const i = href.indexOf('#');
  return i < 0 ? [href, ''] : [href.slice(0, i), href.slice(i + 1)];
}

// Rewrites a link written for GitHub (relative paths) to the matching site page, file or GitHub page.
function resolveLink(href, src) {
  if (!href) return { href };
  if (/^(https?:|mailto:|tel:|data:)/i.test(href)) return { href, external: /^https?:/i.test(href) };
  if (href.startsWith('#')) return { href };
  const [p, hash] = splitHash(href);
  let target;
  try { target = path.posix.normalize(path.posix.join(path.posix.dirname(src), decodeURIComponent(p))); } catch { return { href }; }
  if (target.startsWith('..')) return { href };
  target = target.replace(/\/$/, '');
  const h = hash ? '#' + hash : '';
  if (ROUTE_OF[target] != null) return { href: url(ROUTE_OF[target]) + h };
  if (/\.(svg|png|jpe?g|gif|webp|pdf|xlsx)$/i.test(target) && exists(target)) {
    assetsToCopy.add(target);
    return { href: url(encodeURI(target)) + h };
  }
  const kind = exists(target) && fs.statSync(rel(target)).isDirectory() ? 'tree' : 'blob';
  if (!exists(target)) warn(`broken link in ${src}: ${href}`);
  return { href: `${REPO}/${kind}/${BRANCH}/${encodeURI(target)}${h}`, external: true };
}

md.renderer.rules.link_open = (tokens, idx, opts, env, self) => {
  const t = tokens[idx];
  const r = resolveLink(t.attrGet('href'), env.src);
  t.attrSet('href', r.href);
  if (r.external) { t.attrSet('target', '_blank'); t.attrSet('rel', 'noopener'); }
  return self.renderToken(tokens, idx, opts);
};

md.renderer.rules.image = (tokens, idx, opts, env, self) => {
  const t = tokens[idx];
  const alt = self.renderInlineAsText(t.children, opts, env);
  const r = resolveLink(t.attrGet('src'), env.src);
  env.images.push({ src: r.href, alt });
  return `<img src="${esc(r.href)}" alt="${esc(alt)}" loading="lazy" decoding="async">`;
};

function renderCode(code, lang, env) {
  const l = (lang || '').toLowerCase();
  if (l === 'mermaid') {
    env.mermaid = true;
    return `<figure class="fig fig-mermaid"><div class="fig-frame"><pre class="mermaid">${esc(code)}</pre></div></figure>\n`;
  }
  let body;
  if (l && hljs.getLanguage(l)) {
    try { body = hljs.highlight(code, { language: l, ignoreIllegals: true }).value; } catch { body = esc(code); }
  } else body = esc(code);
  const label = l ? (hljs.getLanguage(l)?.name || l) : 'text';
  return `<div class="code"><div class="code-h"><span>${esc(label)}</span><button class="copy" type="button" aria-label="Copy code">${icon('copy')}<span>Copy</span></button></div><pre><code class="hljs">${body.replace(/\n$/, '')}</code></pre></div>\n`;
}
md.renderer.rules.fence = (tokens, idx, opts, env) => renderCode(tokens[idx].content, (tokens[idx].info || '').trim().split(/\s+/)[0], env);
md.renderer.rules.code_block = (tokens, idx, opts, env) => renderCode(tokens[idx].content, '', env);
md.renderer.rules.table_open = () => '<div class="tbl"><table>\n';
md.renderer.rules.table_close = () => '</table></div>\n';
md.renderer.rules.blockquote_open = () => '<blockquote class="callout">\n';
md.renderer.rules.hr = () => '<hr class="rule">\n';

// ---------- html polish ----------
function polish(html) {
  // standalone images become framed figures you can open at full size
  html = html.replace(/<p>\s*(<img [^>]*>)\s*<\/p>/g, (m, img) => {
    const src = (/src="([^"]*)"/.exec(img) || [])[1] || '';
    const alt = (/alt="([^"]*)"/.exec(img) || [])[1] || '';
    return `<figure class="fig"><a class="fig-frame" href="${src}" target="_blank" rel="noopener" title="Open full size">${img}</a>`
      + (alt ? `<figcaption><span class="fig-tag">Fig</span>${alt}<span class="fig-open">${icon('arrow-up-right')}full size</span></figcaption>` : '')
      + '</figure>';
  });
  // "**Label:** …" line groups become a small spec sheet
  html = html.replace(/<p>([\s\S]*?)<\/p>/g, (m, inner) => {
    const lines = inner.split('\n').map((l) => l.replace(/<br\s*\/?>\s*$/, '').trim()).filter(Boolean);
    if (lines.length < 2 || !lines.every((l) => /^<strong>[^<]{1,40}:<\/strong>/.test(l))) return m;
    return `<div class="specs">${lines.map((l) => `<p class="spec">${l}</p>`).join('')}</div>`;
  });
  // "→" lines become arrow lists
  html = html.replace(/<p>([\s\S]*?)<\/p>/g, (m, inner) => {
    const lines = inner.split('\n');
    if (!lines.some((l) => /^\s*→/.test(l))) return m;
    let out = '';
    let buf = [];
    let items = [];
    const flushP = () => { if (buf.length) { out += `<p class="lead-in">${buf.join(' ')}</p>`; buf = []; } };
    const flushL = () => { if (items.length) { out += `<ul class="arrows">${items.map((i) => `<li>${i}</li>`).join('')}</ul>`; items = []; } };
    for (const l of lines) {
      if (/^\s*→/.test(l)) { flushP(); items.push(l.replace(/^\s*→\s*/, '')); } else { flushL(); if (l.trim()) buf.push(l); }
    }
    flushP(); flushL();
    return out;
  });
  // tables with 3+ columns keep a readable width and scroll sideways on phones
  html = html.replace(/<div class="tbl"><table>([\s\S]*?)<\/table><\/div>/g, (m, inner) => {
    const head = (/<tr>([\s\S]*?)<\/tr>/.exec(inner) || [])[1] || '';
    const n = (head.match(/<th/g) || []).length;
    return `<div class="tbl${n >= 3 ? ' tbl-wide' : ''}"><table>${inner}</table></div>`;
  });
  // status marks in tables become pills
  html = html.replace(/<td>\s*✅\s*([\s\S]*?)<\/td>/g, (m, rest) => `<td><span class="pill done">done</span>${rest.trim() ? ` <span class="pill-note">${rest.trim()}</span>` : ''}</td>`);
  html = html.replace(/<td>\s*⏭️?\s*([\s\S]*?)<\/td>/g, (m, rest) => `<td><span class="pill now">${rest.trim() || 'next'}</span></td>`);
  html = html.replace(/<td>\s*⬜\s*([\s\S]*?)<\/td>/g, (m, rest) => `<td><span class="pill later">to do</span>${rest.trim() ? ` <span class="pill-note">${rest.trim()}</span>` : ''}</td>`);
  return html;
}

function findClose(tokens, i) {
  const open = tokens[i];
  const closeType = open.type.replace('_open', '_close');
  for (let k = i + 1; k < tokens.length; k++) if (tokens[k].type === closeType && tokens[k].level === open.level) return k;
  return i;
}

// <!-- fig: name --> in a doc is replaced by docs/figures/name.html (a study-theme picture in plain HTML).
function injectFigures(html, src) {
  return html.replace(/<!--\s*fig:\s*([\w-]+)\s*-->/g, (_, name) => {
    const own = path.join(HERE, 'pack', 'figures', `${name}.html`);
    const file = THEME === 'docs' && fs.existsSync(own) ? own : path.join(ROOT, 'docs', 'figures', `${name}.html`);
    if (!fs.existsSync(file)) { warn(`${src}: missing figure ${name}`); return ''; }
    return fs.readFileSync(file, 'utf8');
  });
}

// Parses one markdown file into title, lede (the > quote or first paragraph under the title), body html and contents.
function renderDoc(src) {
  const env = { src, images: [], mermaid: false };
  const tokens = md.parse(read(src), env);
  let title = null;
  let lede = '';
  const i = tokens.findIndex((t) => t.type === 'heading_open' && t.tag === 'h1');
  if (i >= 0) {
    title = tokens[i].meta?.text || inlineText(tokens[i + 1]);
    tokens.splice(i, 3);
    const open = tokens[i]?.type;
    if (open === 'blockquote_open' || open === 'paragraph_open') {
      const j = findClose(tokens, i);
      const inner = open === 'blockquote_open' ? tokens.slice(i + 1, j) : tokens.slice(i + 1, j);
      lede = md.renderer.render(inner, md.options, env).replace(/<\/?p>/g, ' ').trim();
      tokens.splice(i, j - i + 1);
    }
  }
  for (let k = tokens.length - 1; k >= 0; k--) {
    if (tokens[k].type !== 'hr') continue;
    if (k === 0 || k === tokens.length - 1 || tokens[k - 1]?.type === 'hr' || tokens[k + 1]?.type === 'heading_open') tokens.splice(k, 1);
  }
  const toc = tokens.filter((t) => t.type === 'heading_open' && (t.tag === 'h2' || t.tag === 'h3'))
    .map((t) => ({ id: t.attrGet('id'), text: t.meta?.text || '', level: t.tag === 'h2' ? 2 : 3 }));
  const html = injectFigures(polish(md.renderer.render(tokens, md.options, env)), src);
  return { title: title || src, lede, html, toc, mermaid: env.mermaid };
}

function searchSections(html, page) {
  const out = [];
  const re = /<h([23]) id="([^"]+)">([\s\S]*?)<\/h\1>/g;
  let last = 0;
  let current = { id: '', title: page.title };
  let m;
  const push = (chunk) => {
    const text = stripTags(chunk.replace(/<a class="hlink"[\s\S]*?<\/a>/g, '').replace(/<div class="code-h">[\s\S]*?<\/div>/g, ' ').replace(/<pre class="mermaid">[\s\S]*?<\/pre>/g, ' '));
    if (!text && !current.id) return;
    out.push({ u: url(page.route) + (current.id ? '#' + current.id : ''), p: page.title, k: page.short, s: current.id ? current.title : '', x: clip(text, 1400) });
  };
  while ((m = re.exec(html))) {
    push(html.slice(last, m.index));
    current = { id: m[2], title: stripTags(m[3].replace(/<a class="hlink"[\s\S]*?<\/a>/g, '')) };
    last = re.lastIndex;
  }
  push(html.slice(last));
  return out;
}

// ---------- pages ----------
let counted = 0;  // pages with no fixed number are numbered in reading order
const pages = ALL.filter((p) => {
  if (!exists(p.src)) { warn(`missing page ${p.src}`); return false; }
  return true;
}).map((p) => ({ ...p, num: p.num ?? String(++counted).padStart(2, '0'), ...renderDoc(p.src) }));

// ---------- layout ----------
const buildStamp = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date()).replace(',', '');

function sidebar(active) {
  const item = (href, label, ic, isActive, extra = '') => `<a class="sb-link${isActive ? ' is-active' : ''}" href="${href}"${isActive ? ' aria-current="page"' : ''}>${icon(ic)}<span class="sb-label">${label}</span>${extra}</a>`;
  return `<aside class="sidebar" id="sidebar" aria-label="Site navigation">
  <div class="sb-top">
    <a class="brand" href="${url()}"><span class="logo">${icon('file-spreadsheet')}</span><span class="brand-t"><b>${esc(SITE_NAME)}</b><small>Enosh RD · FDE take-home</small></span></a>
    <button class="sb-close" type="button" data-nav-close aria-label="Close menu">${icon('x')}</button>
    <button class="sb-collapse" type="button" data-sb-toggle aria-controls="sidebar" aria-expanded="true" aria-label="Hide the menu" title="Hide the menu ( [ )">${icon('panel-left-close')}</button>
  </div>
  <button class="sb-search" type="button" data-search-open>${icon('search')}<span>Search</span><kbd>⌘</kbd><kbd>K</kbd></button>
  <nav class="sb-nav">
    <a class="sb-home${active === '' ? ' is-active' : ''}" href="${url()}"${active === '' ? ' aria-current="page"' : ''}>${icon('house')}<span>Home</span></a>
    ${NAV.map((g) => `<div class="sb-group"><p class="sb-h">${esc(g.group)}</p>
      ${pages.filter((p) => p.group === g.group).map((p) => item(url(p.route), esc(p.short), p.icon, active === p.route, `<span class="sb-n">${p.num}</span>`)).join('\n      ')}
    </div>`).join('\n    ')}
    <div class="sb-group"><p class="sb-h">Files</p>
      ${item(url(CATALOG), 'The Excel catalog', 'download', false)}
      ${item(REPO, 'Code on GitHub', 'git-branch', false)}
    </div>
  </nav>
  <div class="sb-foot">
    <a class="sb-ic" href="${REPO}" target="_blank" rel="noopener" aria-label="The code on GitHub" title="The code on GitHub">${icon('git-branch')}</a>
    <span class="sb-foot-t">Rebuilt on every push</span>
    <button class="theme-tg" type="button" data-theme-toggle aria-label="Switch between light and dark">${icon('sun', 'i-sun')}${icon('moon', 'i-moon')}</button>
  </div>
</aside>`;
}

function sidebarDocs(active) {
  const item = (p) => `<a class="sb-link${active === p.route ? ' is-active' : ''}" href="${url(p.route)}"${active === p.route ? ' aria-current="page"' : ''}>${icon(p.icon)}<span>${esc(p.short)}</span></a>`;
  return `<aside class="sidebar" id="sidebar" aria-label="Site navigation">
  <div class="sb-top">
    <a class="brand" href="${url()}"><span class="mark">${icon('file-spreadsheet')}</span><b>${esc(SITE_NAME)}</b></a>
    <button class="sb-close" type="button" data-nav-close aria-label="Close menu">${icon('x')}</button>
    <button class="sb-collapse" type="button" data-sb-toggle aria-controls="sidebar" aria-expanded="true" aria-label="Hide the menu" title="Hide the menu">${icon('panel-left')}</button>
  </div>
  <button class="sb-search" type="button" data-search-open>${icon('search')}<span>Search</span><kbd>⌘</kbd><kbd>K</kbd></button>
  <a class="sb-home" href="${url(CATALOG)}">${icon('download')}<span>Download the catalog</span></a>
  <nav class="sb-nav">
    ${NAV.map((g) => `<div class="sb-group"><p class="sb-h">${esc(g.group)}</p>
      ${pages.filter((p) => p.group === g.group).map(item).join('\n      ')}
    </div>`).join('\n    ')}
    <div class="sb-group"><p class="sb-h">For the Rapidflare reviewer</p>
      <a class="sb-link" href="${REPO}" target="_blank" rel="noopener">${icon('git-branch')}<span>Code on GitHub</span>${icon('arrow-up-right', 'sb-ext')}</a>
      <a class="sb-link" href="${ENG_SITE}whats-new/" target="_blank" rel="noopener">${icon('layers')}<span>Architecture & v2</span>${icon('arrow-up-right', 'sb-ext')}</a>
    </div>
  </nav>
  <div class="sb-foot">
    <a class="sb-ic" href="${REPO}" target="_blank" rel="noopener" aria-label="The code on GitHub" title="The code on GitHub">${icon('git-branch')}</a>
    <a class="sb-ic" href="${url(CATALOG)}" aria-label="Download the Excel catalog" title="Download the Excel catalog">${icon('sheet')}</a>
    <span class="sb-sp"></span>
    <button class="theme-tg" type="button" data-theme-toggle aria-label="Switch between light and dark">${icon('sun', 'i-sun')}${icon('moon', 'i-moon')}</button>
  </div>
</aside>`;
}

function tocAside(toc) {
  if (!toc || toc.length < 2) return '';
  return `<aside class="toc" aria-label="On this page"><p class="toc-h">${icon('list')}On this page</p><ol>${toc.map((t) => `<li class="l${t.level}"><a href="#${esc(t.id)}">${esc(t.text)}</a></li>`).join('')}</ol></aside>`;
}

function prevNext(page) {
  const i = pages.indexOf(page);
  const prev = pages[i - 1];
  const next = pages[i + 1];
  if (!prev && !next) return '';
  const card = (p, dir) => p ? `<a class="pn pn-${dir}" href="${url(p.route)}"><span class="pn-k">${dir === 'prev' ? icon('arrow-left') + ' Previous' : 'Next ' + icon('arrow-right')}</span><span class="pn-t">${THEME === 'docs' ? '' : p.num + ' · '}${esc(p.short)}</span></a>` : '<span></span>';
  return `<nav class="pn-row" aria-label="Previous and next">${card(prev, 'prev')}${card(next, 'next')}</nav>`;
}

function layout({ page, title, description, body, toc = '', mermaid = false, bodyClass = '' }) {
  const fullTitle = title === SITE_NAME ? `${SITE_NAME} · Rapidflare take-home` : `${title} · ${SITE_NAME}`;
  const canonical = SITE_URL ? SITE_URL + url(page?.route || '') : '';
  return `<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(fullTitle)}</title>
<meta name="description" content="${esc(description || '')}">
<meta name="theme-color" content="${THEME === 'docs' ? '#ffffff' : '#f4efe3'}">
<meta property="og:title" content="${esc(fullTitle)}">
<meta property="og:description" content="${esc(description || '')}">
<meta property="og:type" content="website">
${canonical ? `<link rel="canonical" href="${canonical}"><meta property="og:url" content="${canonical}">` : ''}
<link rel="icon" href="${url('assets/favicon.svg')}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
${THEME === 'docs'
    ? `<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&family=Geist+Mono:wght@500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="${url('assets/docs.css')}">`
    : `<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="${url('assets/style.css')}">`}
<script>try{var t=localStorage.getItem('dc-theme');if(t==='dark'||t==='light')document.documentElement.dataset.theme=t;else if(matchMedia('(prefers-color-scheme: dark)').matches)document.documentElement.dataset.theme='dark';if(localStorage.getItem('dc-sidebar')==='hidden')document.documentElement.dataset.sb='hidden'}catch(e){}</script>
</head>
<body class="${bodyClass}">
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <button class="tb-btn" type="button" data-nav-open aria-label="Open menu" aria-controls="sidebar">${icon('menu')}</button>
  <a class="brand brand-sm" href="${url()}"><span class="logo">${icon('file-spreadsheet')}</span><b>${esc(SITE_NAME)}</b></a>
  <button class="tb-btn" type="button" data-search-open aria-label="Search">${icon('search')}</button>
</header>
<button class="sb-reopen" type="button" data-sb-toggle aria-controls="sidebar" aria-expanded="false" aria-label="Show the menu" title="Show the menu ( [ )"><span class="logo">${icon('file-spreadsheet')}</span>${icon('panel-left-open', 'sb-reopen-ic')}</button>
<div class="shell">
${THEME === 'docs' ? sidebarDocs(page?.route ?? null) : sidebar(page?.route ?? null)}
<div class="scrim" data-nav-close></div>
<main id="main" class="main">
  <div class="grid${toc ? ' has-toc' : ''}">
    <article class="doc">
${body}
    </article>
    ${toc}
  </div>
  ${THEME === 'docs' ? `<footer class="foot"><span>By Enosh RD · a take-home for Rapidflare; not affiliated with NVIDIA or Rapidflare · the datasheets are the synthetic samples from the brief</span></footer>` : `<footer class="foot">
    <span>By Enosh RD · independent take-home, not affiliated with NVIDIA or Rapidflare · the datasheets are the synthetic samples from the brief${page?.src ? ` · <a href="${REPO}/blob/${BRANCH}/${encodeURI(page.src)}" target="_blank" rel="noopener">this page on GitHub</a>` : ''}</span>
    <span>Built from the repo on every push · last build ${esc(buildStamp)} IST</span>
  </footer>`}
</main>
</div>
<div class="search" id="search" hidden>
  <div class="search-scrim" data-search-close></div>
  <div class="search-box" role="dialog" aria-modal="true" aria-label="Search the site">
    <label class="search-in">${icon('search')}<input id="search-q" type="search" placeholder="Search a product, a field or a finding…" autocomplete="off" spellcheck="false" aria-controls="search-res"><kbd data-search-close>Esc</kbd></label>
    <ul class="search-res" id="search-res" role="listbox"></ul>
    <p class="search-foot"><span><kbd>↑</kbd><kbd>↓</kbd> move</span><span><kbd>↵</kbd> open</span><span><kbd>esc</kbd> close</span></p>
  </div>
</div>
<script>window.EJ_BASE=${JSON.stringify(BASE)};</script>
<script src="${url('assets/app.js')}" defer></script>
${mermaid ? `<script src="${url('assets/mermaid.min.js')}" defer></script><script src="${url('assets/mermaid-init.js')}" defer></script>` : ''}
</body>
</html>
`;
}

function pageHeader({ crumbs, chip, title, lede, meta = '', eyebrow = '' }) {
  if (THEME === 'docs') return `<header class="page-h">${eyebrow ? `<p class="eyebrow">${esc(eyebrow)}</p>` : ''}<h1>${title}</h1>${lede ? `<p class="lede">${lede}</p>` : ''}</header>`;
  return `<header class="page-h">
  <div class="page-h-row"><p class="crumbs">${crumbs}</p>${chip ? `<p class="kicker">${chip}</p>` : ''}</div>
  <h1>${title}</h1>
  ${lede ? `<p class="lede">${lede}</p>` : ''}
  ${meta ? `<div class="meta">${meta}</div>` : ''}
</header>`;
}
const crumb = (label, href) => href ? `<a href="${href}">${esc(label)}</a>` : `<span>${esc(label)}</span>`;
const sep = '<span class="crumb-sep">/</span>';

// ---------- doc pages ----------
const outputs = [];
for (const p of pages) {
  const meta = `<a class="chip chip-link" href="${REPO}/blob/${BRANCH}/${encodeURI(p.src)}" target="_blank" rel="noopener">${icon('git-branch')}${esc(p.src)} on GitHub</a>`
    + `<a class="chip chip-link" href="${url(CATALOG)}">${icon('download')}The Excel catalog</a>`;
  const body = pageHeader({
    crumbs: `${crumb('Home', url())}${sep}<span>${esc(p.group.split(' · ')[0])}</span>`,
    chip: `${p.num} · ${esc(p.short)}`, title: esc(p.title), lede: p.lede, meta, eyebrow: p.group,
  }) + (THEME === 'docs' && p.route === '' ? looms() : '') + `\n<div class="prose">${p.html}</div>\n${prevNext(p)}`;
  outputs.push([p.route, layout({ page: p, title: p.title, description: stripTags(p.lede) || p.title, body, toc: tocAside(p.toc), mermaid: p.mermaid, bodyClass: 'k-concept' })]);
}

// ---------- home ----------
function looms() {
  const v = [['loom1', 'Loom 1 · For Rapidflare', 'How I went from datasheets to code, catalog and agent; what fell short; what to automate.'],
    ['loom2', 'Loom 2 · The demo call', 'The agent on NVIDIA Marketplace\'s own catalog, as I would show it to their team.']]
    .filter(([k]) => LINKS[k]);
  if (!v.length) return '';
  return `<section class="hsec" id="videos"><div class="hsec-h"><div><p class="eyebrow">About 5 minutes each</p><h2>Watch</h2></div></div>
  <div class="cgrid">${v.map(([k, t, d]) => `<a class="ccard" href="${esc(LINKS[k])}" target="_blank" rel="noopener">
    <span class="ccard-top"><span class="ccard-ic" data-tone="coral">${icon('video')}</span></span>
    <span class="ccard-t">${esc(t)}</span><span class="ccard-d">${esc(d)}</span>
    <span class="ccard-f"><span>loom.com</span>${icon('arrow-up-right')}</span></a>`).join('')}</div></section>`;
}

function homePage() {
  const home = renderDoc('docs/00-home.md');
  const stat = (n, label) => `<div class="stat"><b>${n}</b><span>${label}</span></div>`;
  const cards = (g) => pages.filter((p) => p.group === g.group).map((p) => `
      <a class="ccard" href="${url(p.route)}">
        <span class="ccard-top"><span class="ccard-ic" data-tone="${p.tone}">${icon(p.icon)}</span><span class="ccard-n">${p.num}</span></span>
        <span class="ccard-t">${esc(p.short)}</span>
        <span class="ccard-d">${esc(clip(stripTags(p.lede), 150))}</span>
        <span class="ccard-f"><span>${esc(p.src)}</span>${icon('arrow-up-right')}</span>
      </a>`).join('');
  const body = `
<section class="hero">
  <div class="hero-main">
    <div class="page-h-row"><p class="crumbs"><span>Rapidflare</span>${sep}<span>Forward Deployed Engineer take-home</span></p><p class="kicker">v2 · Dec 2026</p></div>
    <h1>Datasheets in, <em>one catalog</em> out</h1>
    ${home.lede ? `<p class="lede">${home.lede}</p>` : ''}
    <button class="bigsearch" type="button" data-search-open>${icon('search')}<span>Search a product, a field or a finding…</span><kbd>⌘</kbd><kbd>K</kbd></button>
  </div>
  <aside class="card stats">
    <p class="card-k">In numbers</p>
    <div class="stat-grid">${stat('20', 'PDFs → products')}${stat('591', 'values, each sourced')}${stat('44<small>/44</small>', 'hand-checked values')}${stat('39<small>/39</small>', 'agent eval runs passed')}</div>
    <a class="stats-latest" href="${url(CATALOG)}"><span class="mono">Download</span><span>nvidia_marketplace_catalog.xlsx</span>${icon('arrow-down')}</a>
  </aside>
</section>
${looms()}
<div class="prose">${home.html}</div>
${NAV.map((g) => `<section class="hsec" id="${g.home?.[0] ?? ''}">
  <div class="hsec-h"><div><p class="eyebrow">${g.home?.[1] ?? ''}</p><h2>${esc(g.group.split(' · ')[0])}</h2></div><p class="hsec-note">${g.items.length} pages</p></div>
  <div class="cgrid">${cards(g)}
  </div>
</section>`).join('\n')}`;
  return layout({ page: { route: '', src: 'docs/00-home.md' }, title: SITE_NAME, description: stripTags(home.lede), body, mermaid: home.mermaid, bodyClass: 'k-home' });
}
if (THEME !== 'docs') outputs.push(['', homePage()]);

outputs.push(['404/', layout({
  page: null, title: 'Page not found', description: 'Page not found',
  body: pageHeader({ crumbs: crumb('Home', url()), chip: 'Error 404', title: 'This page is not here', lede: 'Search for it, or start from the home page.' })
    + `<p><button class="bigsearch" type="button" data-search-open>${icon('search')}<span>Search…</span><kbd>⌘</kbd><kbd>K</kbd></button></p>`,
})]);

// ---------- write ----------
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(path.join(OUT, 'assets'), { recursive: true });
for (const [route, html] of outputs) {
  const dir = path.join(OUT, route);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'index.html'), html);
}
fs.copyFileSync(path.join(OUT, '404', 'index.html'), path.join(OUT, '404.html'));
for (const a of assetsToCopy) {
  if (!exists(a)) { warn(`missing file ${a}`); continue; }
  fs.mkdirSync(path.dirname(path.join(OUT, a)), { recursive: true });
  fs.copyFileSync(rel(a), path.join(OUT, a));
}
for (const f of ['style.css', 'docs.css', 'app.js', 'favicon.svg', 'mermaid-init.js']) fs.copyFileSync(path.join(HERE, 'assets', f), path.join(OUT, 'assets', f));
fs.copyFileSync(path.join(HERE, 'node_modules', 'mermaid', 'dist', 'mermaid.min.js'), path.join(OUT, 'assets', 'mermaid.min.js'));

const index = pages.flatMap((p) => searchSections(p.html, p).map((s, i) => (i === 0 && p.lede ? { ...s, x: clip(stripTags(p.lede) + ' ' + s.x, 1400) } : s)));
fs.writeFileSync(path.join(OUT, 'search.json'), JSON.stringify(index));

console.log(`built ${outputs.length} pages, ${index.length} search entries, ${assetsToCopy.size} files, base ${BASE}, theme ${THEME} -> ${path.basename(OUT)}`);
if (warnings.length) { console.log(`${warnings.length} warning(s)`); if (process.env.STRICT) process.exit(1); }
