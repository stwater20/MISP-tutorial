'use strict';

const prefix = document.body.dataset.prefix || '';
const english = document.documentElement.lang === 'en';
const t = (zh, en) => english ? en : zh;
const languageSwitch = document.querySelector('[data-language-switch]');
if (languageSwitch) {
  const alternatePage = languageSwitch.getAttribute('href');
  function updateLanguageSwitch() {
    languageSwitch.setAttribute('href', alternatePage + window.location.hash);
  }
  updateLanguageSwitch();
  window.addEventListener('hashchange', updateLanguageSwitch);
}
const menuButton = document.querySelector('.menu-toggle');
const mobileChapters = document.getElementById('mobile-chapters');

function closeMenu(restoreFocus = false) {
  if (!mobileChapters || mobileChapters.hidden) return;
  mobileChapters.hidden = true;
  menuButton.setAttribute('aria-expanded', 'false');
  if (restoreFocus) menuButton.focus();
}

if (menuButton) {
  menuButton.hidden = false;
  menuButton.addEventListener('click', () => {
    if (!mobileChapters.hidden) {
      closeMenu(true);
      return;
    }
    mobileChapters.hidden = false;
    menuButton.setAttribute('aria-expanded', 'true');
    const current = mobileChapters.querySelector('[aria-current="page"]');
    current?.focus();
  });
  document.addEventListener('click', event => {
    if (!mobileChapters.contains(event.target) && !menuButton.contains(event.target)) closeMenu();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') closeMenu(true);
  });
  window.matchMedia('(max-width: 45rem)').addEventListener('change', event => {
    if (!event.matches) closeMenu();
  });
}

const caseExplorer = document.querySelector('[data-case-explorer]');
if (caseExplorer) {
  const controls = caseExplorer.querySelector('.case-controls');
  const tabs = [...controls.querySelectorAll('button')];
  const details = [...caseExplorer.querySelectorAll('[data-case-detail]')];
  controls.hidden = false;
  controls.addEventListener('click', event => {
    const chosen = event.target.closest('[data-case-tab]');
    if (!chosen) return;
    for (const tab of tabs) tab.setAttribute('aria-pressed', String(tab === chosen));
    for (const detail of details) detail.hidden = detail.dataset.caseDetail !== chosen.dataset.caseTab;
  });
}

const sharingLab = document.querySelector('[data-sharing-lab]');
if (sharingLab) {
  const level = sharingLab.querySelector('select');
  const outcomes = [...sharingLab.querySelectorAll('[data-sharing-result]')];
  function showOutcome() {
    for (const outcome of outcomes) outcome.hidden = outcome.dataset.sharingResult !== level.value;
  }
  level.addEventListener('change', showOutcome);
  showOutcome();
  sharingLab.hidden = false;
}

const tlsLab = document.querySelector('[data-tls-lab]');
if (tlsLab) {
  const issuer = tlsLab.querySelector('#tls-issuer');
  const hostname = tlsLab.querySelector('#tls-hostname');
  const verdict = tlsLab.querySelector('[data-tls-verdict]');
  const copy = tlsLab.querySelector('[data-tls-copy]');
  const reasons = tlsLab.querySelectorAll('[data-tls-reason]');
  function showPullResult() {
    const accepted = issuer.checked && hostname.checked;
    const outcome = accepted ? 'ok' : issuer.checked ? 'name' : 'ca';
    tlsLab.dataset.accepted = String(accepted);
    verdict.textContent = accepted ? t('通過', 'Verified') : t('拒絕', 'Blocked');
    copy.textContent = accepted ? 'v2' : 'v1';
    for (const reason of reasons) reason.hidden = reason.dataset.tlsReason !== outcome;
  }
  tlsLab.addEventListener('change', showPullResult);
  showPullResult();
  tlsLab.hidden = false;
}

const nodeDetails = english ? {
  report: ['An Event describes the observation.', 'An Event records the title, date, threat level, analysis status, and distribution. You still need evidence to establish how its observations are related.'],
  actor: ['A Galaxy provides context.', 'ATT&CK Phishing (T1566) describes the behavior in this case. Attributing the event to a real actor requires additional evidence.'],
  malware: ['An Object groups related fields.', 'A domain-ip Object can capture the association between a domain and its resolved IP address, along with observation timing.'],
  domain: ['An Attribute records a value.', 'login.example is a reserved example domain. Keep unverified or noisy values as context by leaving to_ids off.'],
} : {
  report: ['Event 用來交代這份情資的來龍去脈。', 'Event 是 MISP 的分享單位，記錄標題、日期、威脅等級、分析狀態與分發範圍。同一個 Event 裡的線索共享觀察脈絡。若要主張兩筆線索有因果關係，仍需蒐集證據。'],
  actor: ['Galaxy 提供整理好的分類脈絡。', 'ATT&CK「Phishing - T1566」標記這個案例中觀察到的手法。要把事件歸因給某個真實組織，需要額外證據。'],
  malware: ['Object 把同一筆觀察裡的欄位放在一起。', 'domain-ip Object 可以保留這個網域和所解析 IP 的關係，也能補上觀察時間。'],
  domain: ['Attribute 保存一個具體的值。', 'login.example 是文件保留網域。對未查證或容易誤判的值，先關閉 to_ids，保留它作為分析脈絡。'],
};
const graph = document.querySelector('.graph-demo');
if (graph) {
  const nodes = [...graph.querySelectorAll('[data-node]')];
  graph.addEventListener('click', event => {
    const chosen = event.target.closest('[data-node]');
    if (!chosen) return;
    for (const node of nodes) {
      node.classList.toggle('selected', node === chosen);
      node.setAttribute('aria-pressed', String(node === chosen));
    }
    const [title, description] = nodeDetails[chosen.dataset.node];
    document.getElementById('node-title').textContent = title;
    document.getElementById('node-description').textContent = description;
  });
}

const article = document.querySelector('.chapter-main article');
if (article) {
  const sections = [...article.querySelectorAll(':scope > section[id]')];
  const desktopTOC = document.querySelector('.toc-sidebar .chapter-toc');
  const links = [...desktopTOC.querySelectorAll('a')];
  const progress = document.getElementById('progress-bar');
  const progressText = document.getElementById('progress-text');
  let pendingScroll = false;

  function updateReading() {
    pendingScroll = false;
    const headerBottom = document.querySelector('.header').getBoundingClientRect().bottom;
    const active = sections.findLast(section => section.getBoundingClientRect().top < headerBottom + 60) || sections[0];
    for (const link of links) {
      if (active && link.hash === '#' + active.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    const top = sections[0].getBoundingClientRect().top;
    const bottom = sections.at(-1).getBoundingClientRect().bottom;
    const percentage = Math.round(100 * (window.innerHeight - top) / Math.max(1, bottom - top));
    progress.value = Math.max(0, Math.min(100, percentage));
    progressText.textContent = progress.value + '%';
  }

  window.addEventListener('scroll', () => {
    if (!pendingScroll) {
      pendingScroll = true;
      requestAnimationFrame(updateReading);
    }
  }, { passive: true });
  window.addEventListener('resize', updateReading);
  document.querySelector('.mobile-toc nav').addEventListener('click', event => {
    if (event.target.closest('a')) event.currentTarget.parentElement.open = false;
  });
  progress.closest('.reading-progress').hidden = false;
  updateReading();
}

const READ_KEY = 'sectools.misp.read.v1.';
const marks = [...document.querySelectorAll('[data-read-mark]')];
const chapterOrder = [...new Set(marks.map(mark => mark.dataset.readMark))].sort();
const markButtons = [...document.querySelectorAll('[data-mark-read]')];
const read = new Set();
const count = document.querySelector('[data-learning-count]');
const learningBar = document.querySelector('[data-learning-bar]');
const continueLink = document.querySelector('[data-continue]');
let storageAvailable = true;

try {
  for (const slug of chapterOrder) {
    if (localStorage.getItem(READ_KEY + slug) === '1') read.add(slug);
  }
} catch {
  storageAvailable = false;
}

function renderReadingState() {
  for (const mark of marks) mark.hidden = !read.has(mark.dataset.readMark);
  for (const button of markButtons) {
    const marked = read.has(button.dataset.markRead);
    button.setAttribute('aria-pressed', String(marked));
    button.textContent = marked ? t('✓ 已讀，點此撤銷', '✓ Read · Undo') : t('標記已讀', 'Mark as read');
  }
  for (const note of document.querySelectorAll('[data-storage-note]')) note.hidden = storageAvailable;
  if (!count) return;

  count.textContent = read.size + ' / ' + chapterOrder.length + t(' 章已讀', ' chapters read');
  learningBar.value = read.size;
  const next = chapterOrder.find(slug => !read.has(slug));
  continueLink.href = next ? `chapters/${next}.html` : '#route-setup';
  continueLink.textContent = !next ? t('重溫章節', 'Review chapters') : read.size ? t('繼續學習', 'Continue learning') : t('開始第一章', 'Start the first chapter');
  const nextMark = marks.find(mark => mark.dataset.readMark === next);
  if (nextMark) continueLink.setAttribute('aria-label', continueLink.textContent + ' · ' + nextMark.closest('a').querySelector('strong').textContent);
  else continueLink.removeAttribute('aria-label');
}

for (const button of markButtons) {
  button.addEventListener('click', () => {
    const slug = button.dataset.markRead;
    const nowRead = !read.has(slug);
    if (nowRead) read.add(slug);
    else read.delete(slug);
    try {
      if (nowRead) localStorage.setItem(READ_KEY + slug, '1');
      else localStorage.removeItem(READ_KEY + slug);
    } catch {
      storageAvailable = false;
    }
    renderReadingState();
  });
}

window.addEventListener('storage', event => {
  if (!event.key) {
    read.clear();
  } else if (event.key.startsWith(READ_KEY)) {
    const slug = event.key.slice(READ_KEY.length);
    if (!chapterOrder.includes(slug)) return;
    if (event.newValue === '1') read.add(slug);
    else read.delete(slug);
  } else {
    return;
  }
  renderReadingState();
});

for (const control of document.querySelectorAll('[data-learning-controls]')) control.hidden = false;
renderReadingState();

const dialog = document.getElementById('search-dialog');
const trigger = document.querySelector('.search-trigger');
const input = document.getElementById('search-input');
const results = document.getElementById('search-results');
const status = document.getElementById('search-status');
let searchIndex = null;
let loading = false;
let searchReturnFocus = null;

function normalize(value) {
  return value.normalize('NFKC').toLocaleLowerCase(english ? 'en' : 'zh-TW');
}

async function loadSearch() {
  if (searchIndex || loading) return;
  loading = true;
  status.textContent = t('正在載入搜尋索引…', 'Loading the search index…');
  try {
    const response = await fetch(document.body.dataset.searchIndex || prefix + 'assets/search-index.json', { cache: 'no-cache' });
    if (!response.ok) throw new Error('Search index unavailable');
    const chapters = await response.json();
    searchIndex = chapters.flatMap(chapter => chapter.sections.map(section => ({
      url: chapter.url + '#' + encodeURIComponent(section.id),
      chapter: chapter.title,
      title: section.title,
      text: section.text,
      chapterKey: normalize(chapter.title),
      headingKey: normalize(section.title),
      textKey: normalize(section.text),
    })));
    search();
  } catch {
    status.textContent = t('搜尋索引暫時無法載入。請使用學習路線，或關閉搜尋後重試。', 'The search index did not load. Use the learning path or reopen search to retry.');
  } finally {
    loading = false;
  }
}

function search() {
  if (!searchIndex) return;
  results.replaceChildren();
  const query = normalize(input.value).trim();
  const terms = query.split(/\s+/).filter(Boolean);
  if (!terms.length) {
    status.textContent = t('輸入主題，即可跳至相關段落。', 'Enter a topic to jump to a matching section.');
    return;
  }

  const matches = [];
  for (const section of searchIndex) {
    const score = terms.reduce((total, term) => {
      return total + 6 * Number(section.headingKey.includes(term)) + 3 * Number(section.chapterKey.includes(term)) + Number(section.textKey.includes(term));
    }, 0);
    if (score && terms.every(term => section.headingKey.includes(term) || section.chapterKey.includes(term) || section.textKey.includes(term))) {
      matches.push({ section, score: score + 2 * Number(section.headingKey.includes(query)) });
    }
  }
  matches.sort((left, right) => right.score - left.score);
  const limit = 12;
  const shown = matches.slice(0, limit);
  const more = matches.length > limit;
  status.textContent = matches.length
    ? t(`找到 ${matches.length} 個相關段落${more ? `，顯示最相關的 ${limit} 個` : ''}`,
        `${matches.length} matching ${matches.length === 1 ? 'section' : 'sections'}${more ? ` · showing the top ${limit}` : ''}`)
    : t('找不到符合的段落，試試縮短關鍵字。', 'No matching sections. Try a shorter query.');

  for (const { section } of shown) {
    const li = document.createElement('li');
    const link = document.createElement('a');
    const chapter = document.createElement('small');
    const title = document.createElement('strong');
    const excerpt = document.createElement('span');
    const matchAt = section.textKey.indexOf(terms[0]);
    const start = Math.max(0, matchAt - 35);
    const end = start + 99;
    link.href = prefix + section.url;
    chapter.textContent = section.chapter;
    title.textContent = section.title;
    excerpt.className = 'search-excerpt';
    excerpt.textContent = (start ? '…' : '') + section.text.slice(start, end) + (section.text.length > end ? '…' : '');
    link.append(chapter, title, excerpt);
    li.append(link);
    results.append(li);
  }
}

function openSearch() {
  if (dialog.open) return;
  searchReturnFocus = mobileChapters?.contains(document.activeElement) ? menuButton : document.activeElement;
  closeMenu();
  dialog.showModal();
  if (searchIndex) search();
  else loadSearch();
  input.focus();
}

if (typeof dialog.showModal === 'function') {
  trigger.hidden = false;
  trigger.addEventListener('click', openSearch);
  document.getElementById('close-search').addEventListener('click', () => dialog.close());
  input.addEventListener('input', search);
  dialog.addEventListener('close', () => searchReturnFocus?.focus());
  dialog.addEventListener('click', event => {
    const suggestion = event.target.closest('[data-search-query]');
    if (suggestion) {
      input.value = suggestion.dataset.searchQuery;
      search();
      input.focus();
    }
    if (event.target === dialog) {
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    }
  });
  results.addEventListener('click', event => {
    if (event.target.closest('a')) {
      searchReturnFocus = null;
      dialog.close();
    }
  });
  input.addEventListener('keydown', event => {
    if (event.isComposing || event.key !== 'Enter') return;
    const firstResult = results.querySelector('a');
    if (firstResult) firstResult.click();
  });
  document.addEventListener('keydown', event => {
    if (event.isComposing || event.defaultPrevented || dialog.open) return;
    const editing = event.target.closest('input, textarea, select, [contenteditable="true"]');
    const slash = event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !editing;
    const shortcut = event.key.toLowerCase() === 'k' && (event.metaKey || event.ctrlKey);
    if (slash || shortcut) {
      event.preventDefault();
      openSearch();
    }
  });
}

for (const container of document.querySelectorAll('.terminal pre, .table-wrap')) {
  function updateOverflow() {
    const scrollable = container.scrollWidth > container.clientWidth || container.scrollHeight > container.clientHeight;
    if (scrollable) container.tabIndex = 0;
    else container.removeAttribute('tabindex');
  }
  updateOverflow();
  if ('ResizeObserver' in window) new ResizeObserver(updateOverflow).observe(container);
}

for (const terminal of document.querySelectorAll('.terminal:not([data-output])')) {
  const code = terminal.querySelector('pre code');
  if (!code) continue;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy-code';
  button.textContent = t('複製', 'Copy');
  const label = terminal.querySelector('.terminal-title,.terminal-label');
  if (label) label.append(button);
  else terminal.prepend(button);
  let resetButton;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = t('已複製', 'Copied');
    } catch {
      button.textContent = t('請手動選取複製', 'Select and copy');
    }
    clearTimeout(resetButton);
    resetButton = setTimeout(() => { button.textContent = t('複製', 'Copy'); }, 2200);
  });
}
