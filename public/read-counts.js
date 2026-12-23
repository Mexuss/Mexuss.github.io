// Public chapter view counts. No API secrets belong in this client-side module.
let endpoint = '';
let ready = Promise.resolve(false);
const counted = new Set();
const chapterPath = chapter => `/chapters/${chapter.id}`;

export function configureCounts(code) {
  if (!code || !/^[a-z0-9-]+$/i.test(code)) return;
  endpoint = `https://${code}.goatcounter.com`;
  ready = new Promise(resolve => {
    window.goatcounter = { no_onload: true, endpoint: `${endpoint}/count` };
    const script = document.createElement('script');
    script.src = 'https://gc.zgo.at/count.js'; script.async = true;
    script.onload = () => resolve(true); script.onerror = () => resolve(false);
    document.head.append(script);
  });
}

export async function showCount(element, chapter) {
  element.textContent = endpoint ? 'Loading views…' : 'Views —';
  element.title = 'Chapter opens, not verified completed reads or unique people.';
  if (!endpoint) return;
  try {
    const response = await fetch(`${endpoint}/counter/${encodeURIComponent(chapterPath(chapter))}.json`, { signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error('Count unavailable');
    const data = await response.json();
    if (typeof data.count !== 'string' && typeof data.count !== 'number') throw new Error('Invalid count');
    element.textContent = `${data.count} views`;
  } catch { element.textContent = 'Views —'; }
}

export async function countOpen(chapter) {
  if (!endpoint || counted.has(chapter.id) || !await ready) return;
  if (window.goatcounter.filter()) return;
  counted.add(chapter.id);
  window.goatcounter.count({ path: chapterPath(chapter), title: chapter.title });
}
