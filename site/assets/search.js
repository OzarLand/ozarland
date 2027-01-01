// Searches the titles and descriptions of every page of OzarLand. Each site publishes the list of its pages
// (llms.txt, and portal-search.json for the Academy). The lists come here, and what is typed goes nowhere.
const ACADEMY = 'https://academy.ozarland.com/';
const LISTS = [['Lab', 'https://labs.ozarland.com/llms.txt'], ['AI', 'https://ai.ozarland.com/llms.txt'], ['Book', 'https://book.ozarland.com/llms.txt']];
const input = document.querySelector('#q');
const status = document.querySelector('#status');
const results = document.querySelector('#results');
const help = document.querySelector('#help');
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

// Words that readers and pages use for the same thing: typing one finds the others.
const SAME = [['vm', 'vms', 'instance', 'instances'], ['unreachable', 'ping', 'reach'], ['start', 'boot', 'build'], ['ip', 'address', 'dhcp'], ['disk', 'volume', 'volumes']];
const SMALL = new Set(['a', 'an', 'the', 'is', 'my', 'to', 'of', 'in', 'on', 'not', 'no', 'does', 'do', 'cannot', 'can', 'cant']);
const forms = (word) => SAME.find((group) => group.includes(word)) ?? [word];
const has = (text, word) => forms(word).some((form) => text.includes(form));

function line([, page]) {
  const item = document.createElement('li');
  const kind = document.createElement('span');
  const link = document.createElement('a');
  kind.textContent = page.kind;
  link.textContent = page.title;
  link.href = page.url;
  item.append(kind, link);
  if (page.about) { const about = document.createElement('p'); about.textContent = page.about; item.append(about); }
  return item;
}

/** One line per page: its first match, which is the page itself before its headings. */
function rank(pages, words, every) {
  const matches = pages.map((page) => [words.filter((word) => has(page.all, word)).length, words.filter((word) => has(page.head, word)).length, page])
    .filter(([all]) => (every ? all === words.length : all > 0))
    .sort((a, b) => b[0] - a[0] || b[1] - a[1]).map(([, head, page]) => [head, page]);
  const seen = new Set();
  return matches.filter(([, { url }]) => { const page = url.split('#')[0]; return !seen.has(page) && seen.add(page); });
}

function show({ pages, missing }) {
  const typed = plain(input.value).split(/\s+/).filter(Boolean);
  const kept = typed.filter((word) => !SMALL.has(word));
  const words = kept.length ? kept : typed;
  results.replaceChildren();
  help.hidden = true;
  const lost = missing.length ? ` The list of these did not load: ${missing.join(', ')}.` : '';
  if (!words.length) { status.textContent = `Ready.${lost}`; return; }
  let found = rank(pages, words, true);
  if (found.length) {
    status.textContent = (found.length > MOST ? `${found.length} results, the first ${MOST} are shown.` : `${found.length} ${found.length === 1 ? 'result' : 'results'}.`) + lost;
  } else {
    // Nothing has every word: show what has some of them, and two other ways in.
    found = words.length > 1 ? rank(pages, words, false) : [];
    status.textContent = (found.length ? 'No page has all these words. These have some of them.' : 'No page has these words. Try fewer words, or another one.') + lost;
    help.hidden = false;
  }
  results.append(...found.slice(0, MOST).map(line));
}

input.value = new URLSearchParams(location.search).get('q') ?? '';
input.disabled = false;
status.textContent = 'Loading the list of pages.';
const loaded = await load();
show(loaded);
input.addEventListener('input', () => show(loaded));
