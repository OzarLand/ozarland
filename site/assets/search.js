// Searches the titles and descriptions of every page of OzarLand. Each site publishes the list of its pages
// (llms.txt, and portal-search.json for the Academy). The lists come here, and what is typed goes nowhere.
const ACADEMY = 'https://academy.ozarland.com/';
const LISTS = [['Lab', 'https://labs.ozarland.com/llms.txt'], ['AI', 'https://ai.ozarland.com/llms.txt'], ['Book', 'https://book.ozarland.com/llms.txt']];
const input = document.querySelector('#q');
const status = document.querySelector('#status');
const results = document.querySelector('#results');
const plain = (text) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const MOST = 40;

/** `- [Title](address): description`, the lines of an llms.txt. */
const lines = (kind, text) => [...text.matchAll(/^- \[(.+?)\]\(<?(https:[^)>\s]+)>?\)(?: \(\[Markdown\]\([^)]*\)\))?:? ?(.*)$/gm)]
  .map(([, title, url, about]) => ({ kind, title, url: url.replace(/index\.md$/, ''), about }));
const get = async (url) => { const answer = await fetch(url); if (!answer.ok) throw new Error(url); return answer; };

async function load() {
  const missing = [];
  const safe = (name, work) => work.catch(() => { missing.push(name); return []; });
  const parts = await Promise.all([
    ...LISTS.map(([kind, url]) => safe(kind, get(url).then((a) => a.text()).then((text) => lines(kind, text)))),
    safe('Academy', get(`${ACADEMY}assets/data/portal-search.json`).then((a) => a.json()).then(academy)),
  ]);
  return { pages: parts.flat().map((page) => ({ ...page, head: plain(page.title), all: plain(`${page.title} ${page.about}`) })), missing };
}

/** The Academy lists its pages and their headings: [site, address, title of the page, heading, text]. */
const academy = ({ sites, entries }) => entries.map(([site, address, title, heading, about]) => ({
  kind: sites[site].title, title: heading ? `${title}: ${heading}` : title, url: ACADEMY + sites[site].path + address, about,
}));

function show({ pages, missing }) {
  const words = plain(input.value).split(/\s+/).filter(Boolean);
  results.replaceChildren();
  const lost = missing.length ? ` The list of these did not load: ${missing.join(', ')}.` : '';
  if (!words.length) { status.textContent = `Ready.${lost}`; return; }
  const matches = pages.filter((page) => words.every((word) => page.all.includes(word)))
    .map((page) => [words.filter((word) => page.head.includes(word)).length, page]).sort((a, b) => b[0] - a[0]);
  // One line per page: its first match, which is the page itself before its headings.
  const seen = new Set();
  const found = matches.filter(([, { url }]) => { const page = url.split('#')[0]; return !seen.has(page) && seen.add(page); });
  status.textContent = (found.length > MOST ? `${found.length} results, the first ${MOST} are shown.` : `${found.length} ${found.length === 1 ? 'result' : 'results'}.`) + lost;
  for (const [, page] of found.slice(0, MOST)) {
    const item = document.createElement('li');
    const kind = document.createElement('span');
    const link = document.createElement('a');
    kind.textContent = page.kind;
    link.textContent = page.title;
    link.href = page.url;
    item.append(kind, link);
    if (page.about) { const about = document.createElement('p'); about.textContent = page.about; item.append(about); }
    results.append(item);
  }
}

input.value = new URLSearchParams(location.search).get('q') ?? '';
input.disabled = false;
status.textContent = 'Loading the list of pages.';
const loaded = await load();
show(loaded);
input.addEventListener('input', () => show(loaded));
