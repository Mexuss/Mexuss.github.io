import { configureCounts, showCount, countOpen } from './read-counts.js';
const $ = (id) => document.getElementById(id);
const store = { get(key, fallback = null) { try { return localStorage.getItem(key) ?? fallback; } catch { return fallback; } }, set(key, value) { try { localStorage.setItem(key, value); } catch {} } };
const CATALOG_REFRESH_INTERVAL = 60_000;
let chapters = [], bundledChapters = [], catalogUrl, catalogRefreshing = false, active, current = 1, observer, restoreScrollFrame, routeVersion = 0;
let mode = store.get('comic-mode', 'paged');
if (!['paged', 'scroll'].includes(mode)) mode = 'paged';
let themePreference = store.get('comic-theme');
const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
function applyTheme(preference = themePreference) {
  const dark = preference ? preference === 'dark' : systemTheme.matches;
  document.body.classList.toggle('dark', dark);
  document.body.classList.toggle('light', preference === 'light');
  $('theme-color').content = dark ? '#1a1917' : '#F7F3E8';
}
applyTheme();
systemTheme.addEventListener('change', () => {
  if (!themePreference) applyTheme(null);
});
const progressKey = (chapter) => `comic-progress-${chapter.id}`;
function savedPage(chapter) { return Math.max(1, Math.min(chapter.pages.length, Number(store.get(progressKey(chapter), '1')) || 1)); }
function pageURL(chapter) { return `#read/${encodeURIComponent(chapter.id)}`; }
function make(tag, text, cls) { const el = document.createElement(tag); if (text) el.textContent = text; if (cls) el.className = cls; return el; }
function validAnnouncementImage(source) {
  if (!source.startsWith('images/') || source.includes('\\')
    || source.split('/').some(part => part === '.' || part === '..')) return false;
  try {
    const base = new URL('.', location.href);
    const imageDirectory = new URL('images/', base);
    const url = new URL(source, base);
    return url.origin === location.origin && url.pathname.startsWith(imageDirectory.pathname)
      && /\.(?:avif|gif|jpe?g|png|webp)$/i.test(url.pathname);
  } catch {
    return false;
  }
}
async function loadAnnouncements() {
  const content = $('announcement-copy');
  try {
    const response = await fetch('announcements.txt', { cache: 'no-store' });
    if (!response.ok) throw new Error(`Announcement request failed with HTTP ${response.status}.`);
    const text = await response.text();
    const announcements = [];
    let announcement, paragraph = [];
    const finishParagraph = () => {
      if (announcement && paragraph.length) announcement.paragraphs.push(paragraph.join(' '));
      paragraph = [];
    };
    for (const line of text.split(/\r?\n/)) {
      const heading = line.match(/^#\s+(.+?)\s*$/);
      const image = line.match(/^!\[([^\]]+)\]\(([^)]+)\)$/);
      if (heading) {
        finishParagraph();
        if (announcement) announcements.push(announcement);
        announcement = { title: heading[1].trim(), paragraphs: [], image: null };
      } else if (image) {
        if (!announcement) throw new Error('Each announcement must start with a "# Title" line.');
        finishParagraph();
        if (announcement.image) throw new Error(`Announcement "${announcement.title}" has more than one image.`);
        const alt = image[1].trim();
        const src = image[2].trim();
        if (!alt || !validAnnouncementImage(src)) {
          throw new Error(`Announcement "${announcement.title}" has an invalid image. Use a local image path and alt text.`);
        }
        announcement.image = { alt, src };
      } else if (line.trim()) {
        if (!announcement) throw new Error('Each announcement must start with a "# Title" line.');
        paragraph.push(line.trim());
      } else {
        finishParagraph();
      }
    }
    finishParagraph();
    if (announcement) announcements.push(announcement);
    let imageIndex = 0;
    content.replaceChildren(...announcements.map(({ title, paragraphs, image }) => {
      const item = make('article', '', 'announcement-item');
      const body = make('div', '', 'announcement-content');
      body.append(make('h3', title), ...paragraphs.map(paragraphText => make('p', paragraphText)));
      if (image) {
        const img = make('img');
        img.src = image.src;
        img.alt = image.alt;
        img.loading = 'lazy';
        img.className = 'announcement-image';
        item.classList.add(imageIndex++ % 2 === 0 ? 'announcement-image-right' : 'announcement-image-left');
        item.append(img, body);
      } else {
        item.append(body);
      }
      return item;
    }));
  } catch (error) {
    content.replaceChildren(make('p', 'Announcements could not be loaded.'));
    console.error('Could not load announcements:', error);
  }
}
void loadAnnouncements();
function renderLibrary() {
  $('cards').replaceChildren();
  $('count').textContent = `${String(chapters.length).padStart(2, '0')} CHAPTER${chapters.length === 1 ? '' : 'S'}`;
  let countAddedToStory = false;
  const groups = new Map();
  for (const [index, chapter] of chapters.entries()) {
    const path = chapter.groups || [];
    const key = JSON.stringify(path);
    if (!groups.has(key)) {
      const section = make('section', '', 'chapter-group');
      if (path.length) {
        const heading = make('div', '', 'group-heading');
        heading.append(make('h3', path.join(' / '), 'group-title'));
        if (!countAddedToStory) {
          heading.append(make('span', $('count').textContent, 'group-count'));
          countAddedToStory = true;
        }
        section.append(heading);
      }
      const cards = make('div', '', 'cards'); section.append(cards);
      $('cards').append(section); groups.set(key, cards);
    }
    const card = make('a', '', 'card'); card.href = pageURL(chapter);
    const cover = make('div', '', 'cover'); const img = make('img'); img.src = chapter.cover; img.alt = `Cover of ${chapter.title}`; img.loading = 'lazy';
    cover.append(img, make('span', chapter.label || chapter.title));
    const detail = make('p', `${chapter.pages.length} pages`); detail.append(make('span', savedPage(chapter) > 1 ? `Continue · p. ${savedPage(chapter)} ↗` : 'Start reading ↗'));
    const views = make('p', '', 'chapter-views');
    showCount(views, chapter);
    card.append(cover, make('h3', chapter.title), detail, views); groups.get(key).append(card);
  }
  if (!chapters.length) $('cards').append(make('p', 'Your collection starts here. Publish your first PDF to open a new chapter.'));
}
function validateCatalog(catalog) {
  if (!Array.isArray(catalog) || !catalog.length) throw new Error('The R2 catalog must contain at least one chapter.');
  const catalogLocation = new URL(catalogUrl);
  const chapterAssetsPath = new URL('chapters/', catalogLocation).pathname;
  const ids = new Set();
  for (const [index, chapter] of catalog.entries()) {
    if (!chapter || typeof chapter !== 'object' || Array.isArray(chapter)
      || typeof chapter.id !== 'string' || !chapter.id
      || typeof chapter.title !== 'string' || !chapter.title
      || typeof chapter.cover !== 'string'
      || !Array.isArray(chapter.pages) || !chapter.pages.length) {
      throw new Error(`The R2 catalog contains an invalid chapter at position ${index + 1}.`);
    }
    if (ids.has(chapter.id)) throw new Error(`The R2 catalog contains duplicate chapter ID "${chapter.id}".`);
    ids.add(chapter.id);
    if (chapter.groups !== undefined && (!Array.isArray(chapter.groups) || chapter.groups.some(group => typeof group !== 'string'))) {
      throw new Error(`Chapter "${chapter.id}" has invalid groups.`);
    }
    const validateImageUrl = (value) => {
      if (typeof value !== 'string') return false;
      try {
        const url = new URL(value);
        return url.protocol === 'https:' && url.origin === catalogLocation.origin
          && url.pathname.startsWith(chapterAssetsPath);
      } catch {
        return false;
      }
    };
    if (!validateImageUrl(chapter.cover)) throw new Error(`Chapter "${chapter.id}" has an invalid cover URL.`);
    for (const [pageIndex, page] of chapter.pages.entries()) {
      if (!page || typeof page !== 'object' || !validateImageUrl(page.src)
        || !Number.isFinite(page.width) || page.width <= 0
        || !Number.isFinite(page.height) || page.height <= 0) {
        throw new Error(`Chapter "${chapter.id}" has an invalid page at position ${pageIndex + 1}.`);
      }
    }
  }
  return catalog;
}
async function refreshR2Catalog() {
  if (catalogRefreshing) return;
  catalogRefreshing = true;
  try {
    const response = await fetch(catalogUrl, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error(`Catalog request failed with HTTP ${response.status}.`);
    const remoteChapters = validateCatalog(await response.json());
    const merged = new Map(bundledChapters.map(chapter => [chapter.id, chapter]));
    for (const chapter of remoteChapters) merged.set(chapter.id, chapter);
    const updatedChapters = [...merged.values()];
    const changed = JSON.stringify(updatedChapters) !== JSON.stringify(chapters);
    chapters = updatedChapters;
    $('catalog-status').hidden = true;
    $('catalog-status').textContent = '';
    if (changed && !active) renderLibrary();
  } catch (error) {
    $('catalog-status').textContent = 'Live updates are unavailable. Showing the last published collection.';
    $('catalog-status').hidden = false;
    console.warn('Could not refresh the R2 comic catalog:', error);
  } finally {
    catalogRefreshing = false;
  }
}
function updatePosition() {
  const pageNumber = current === 1 ? '--' : String(current - 1);
  $('position').textContent = `${pageNumber} / ${active.pages.length - 1}`; $('page-select').value = current;
  $('previous').disabled = current === 1; $('next').disabled = current === active.pages.length;
  store.set(progressKey(active), current);
}
function renderPages() {
  cancelAnimationFrame(restoreScrollFrame);
  observer?.disconnect(); $('pages').replaceChildren();
  $('paged').setAttribute('aria-pressed', mode === 'paged'); $('scroll').setAttribute('aria-pressed', mode === 'scroll');
  const entries = mode === 'paged' ? [[current - 1, active.pages[current - 1]]] : [...active.pages.entries()];
  for (const [index, page] of entries) {
    const wrap = make('div', '', 'page-wrap'); wrap.id = `page-${index + 1}`; wrap.dataset.page = index + 1;
    wrap.classList.toggle('page-navigation-enabled', mode === 'paged');
    const img = make('img', '', 'page'); img.alt = `${active.title} — page ${index + 1}`; img.width = page.width; img.height = page.height; img.src = page.src;
    img.loading = Math.abs(index + 1 - current) <= 1 ? 'eager' : 'lazy'; img.decoding = 'async';
    img.addEventListener('click', (event) => {
      if (mode !== 'paged') return;
      const bounds = img.getBoundingClientRect();
      navigate(event.clientX < bounds.left + bounds.width / 2 ? current - 1 : current + 1);
    });
    img.addEventListener('error', () => { const message = make('p', 'This page could not be loaded. ', 'page-error'); const retry = make('button', 'Try again'); retry.onclick = () => { message.remove(); img.src = page.src + '?retry=' + Date.now(); }; message.append(retry); wrap.append(message); }, { once: true });
    wrap.append(img); $('pages').append(wrap);
  }
  if (mode === 'scroll') {
    observer = new IntersectionObserver((entries) => {
      if (!active || $('reader').hidden) return;
      const visible = entries.filter(e => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
      if (visible.length) { current = Number(visible[0].target.dataset.page); updatePosition(); }
    }, { rootMargin: '-15% 0px -45% 0px', threshold: 0 });
    document.querySelectorAll('.page-wrap').forEach(el => observer.observe(el));
    restoreScrollFrame = requestAnimationFrame(() => {
      if (active && !$('reader').hidden) $(`page-${current}`)?.scrollIntoView({ block: 'start' });
    });
  }
  updatePosition();
}
function navigate(page) {
  current = Math.max(1, Math.min(active.pages.length, page));
  if (mode === 'scroll') { $(`page-${current}`).scrollIntoView({ behavior: 'smooth', block: 'start' }); updatePosition(); }
  else { renderPages(); $('reader-status').scrollIntoView({ block: 'start' }); }
}
async function route() {
  const version = ++routeVersion;
  observer?.disconnect();
  cancelAnimationFrame(restoreScrollFrame);
  let id; try { id = decodeURIComponent(location.hash.match(/^#read\/(.+)$/)?.[1] || ''); } catch { id = ''; }
  const target = chapters.find(c => c.id === id);
  if (!target) {
    await leaveFullscreen();
    if (version !== routeVersion) return;
  }
  active = target;
  $('library').hidden = !!active; $('reader').hidden = !active;
  if (!active) {
    $('pages').replaceChildren();
    $('reader').scrollTop = 0;
    renderLibrary();
    if (location.hash !== '#chapters') window.scrollTo(0, 0);
    return;
  }
  current = savedPage(active); $('chapter-title').textContent = active.title; document.title = `${active.title} · Comic Reader`;
  $('chapter-select').replaceChildren(...chapters.map(chapter => {
    const label = chapter.label ? `${chapter.label} — ${chapter.title}` : chapter.title;
    const option = make('option', label);
    option.value = chapter.id;
    return option;
  }));
  $('chapter-select').value = active.id;
  countOpen(active);
  $('page-select').replaceChildren(...active.pages.map((_, i) => { const o = make('option', i === 0 ? '--' : String(i)); o.value = i + 1; return o; }));
  $('total').textContent = ` of ${active.pages.length - 1}`;
  $('reader-status').textContent = 'Use ← and → to navigate. Your reading progress is saved automatically.';
  $('next-chapter').replaceChildren();
  const siblings = chapters.filter(c => (c.groups?.[0] || '') === (active.groups?.[0] || ''));
  const next = siblings[siblings.indexOf(active) + 1];
  if (next) { const link = make('a', `Next chapter: ${next.title} →`, 'primary'); link.href = pageURL(next); $('next-chapter').append(link); }
  renderPages(); if (mode === 'paged') window.scrollTo(0, 0);
}
$('previous').onclick = () => navigate(current - 1);
function setToolbarCollapsed(collapsed) {
  $('reader-controls').hidden = collapsed;
  $('reader-toolbar').classList.toggle('collapsed', collapsed);
  $('toolbar-toggle').setAttribute('aria-expanded', String(!collapsed));
  const label = collapsed ? 'Show reading menu' : 'Hide reading menu';
  $('toolbar-toggle').setAttribute('aria-label', label);
  $('toolbar-toggle').title = label;
}
$('toolbar-toggle').onclick = () => setToolbarCollapsed(!$('reader-controls').hidden);
$('next').onclick = () => navigate(current + 1);
$('chapter-select').onchange = (event) => {
  const chapter = chapters.find(item => item.id === event.currentTarget.value);
  if (chapter) location.hash = pageURL(chapter);
};
$('page-select').onchange = (event) => navigate(Number(event.target.value));
for (const value of ['paged', 'scroll']) $(value).onclick = () => { mode = value; store.set('comic-mode', mode); renderPages(); };
function toggleTheme() {
  themePreference = document.body.classList.contains('dark') ? 'light' : 'dark';
  store.set('comic-theme', themePreference);
  applyTheme(themePreference);
}
$('theme').onclick = toggleTheme;
$('theme-library').onclick = toggleTheme;
async function leaveFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (document.webkitFullscreenElement) document.webkitExitFullscreen();
  } catch (error) { console.warn('Could not exit full screen:', error); }
}
$('fullscreen').onclick = async () => {
  try {
    if (document.fullscreenElement || document.webkitFullscreenElement) await leaveFullscreen();
    // Keep the fullscreen container visible when changing between reader and collection.
    else if (document.documentElement.requestFullscreen) await document.documentElement.requestFullscreen();
    else document.documentElement.webkitRequestFullscreen();
  } catch { $('reader-status').textContent = 'Full screen is not available in this browser.'; }
};
document.querySelector('.toolbar-back').addEventListener('click', async (event) => {
  event.preventDefault();
  observer?.disconnect();
  cancelAnimationFrame(restoreScrollFrame);
  await leaveFullscreen();
  history.pushState(null, '', location.pathname + location.search);
  await route();
});
document.addEventListener('keydown', event => {
  if (!active || /INPUT|SELECT|TEXTAREA|BUTTON/.test(event.target.tagName) || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') { event.preventDefault(); navigate(current + (event.key === 'ArrowRight' ? 1 : -1)); }
});
window.addEventListener('hashchange', route);
try {
  const [libraryResponse, siteResponse] = await Promise.all([fetch('library.json', { cache: 'no-store' }), fetch('site.json', { cache: 'no-store' })]);
  if (!libraryResponse.ok || !siteResponse.ok) throw new Error('Library manifest unavailable');
  bundledChapters = await libraryResponse.json();
  chapters = bundledChapters;
  const site = await siteResponse.json();
  const localPreview = site.localPreview === true;
  const catalogLocation = new URL(site.catalogUrl);
  if (catalogLocation.protocol !== 'https:' || catalogLocation.username || catalogLocation.password) {
    throw new Error('site.json catalogUrl must be a public HTTPS URL.');
  }
  catalogUrl = catalogLocation.href;
  configureCounts(localPreview ? '' : site.goatcounterCode);
  document.querySelectorAll('[data-title]').forEach(el => el.textContent = site.title);
  $('subtitle').textContent = site.subtitle; $('author').textContent = site.author;
  for (const social of site.socials || []) {
    let url;
    try { url = new URL(social.url); } catch {}
    const valid = url && ['https:', 'http:'].includes(url.protocol);
    const link = make(valid ? 'a' : 'span', social.label + (valid ? ' ↗' : ''), 'social-link');
    if (valid) { link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.setAttribute('aria-label', `${social.label} (opens in a new tab)`); }
    else { link.classList.add('social-pending'); link.title = 'Coming soon'; }
    $('social-links').append(link);
  }
  route();
  if (!localPreview) {
    await refreshR2Catalog();
    window.setInterval(() => {
      if (!document.hidden) void refreshR2Catalog();
    }, CATALOG_REFRESH_INTERVAL);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) void refreshR2Catalog();
    });
  }
} catch (error) { $('cards').textContent = 'The collection could not be loaded. Reload the page and check that the complete site has been published.'; console.error(error); }
