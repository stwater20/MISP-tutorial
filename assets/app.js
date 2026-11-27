'use strict';
const menuButton = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
function closeMenu() { sidebar.classList.remove('open'); menuButton.setAttribute('aria-expanded', 'false'); }
menuButton.addEventListener('click', () => { const open = sidebar.classList.toggle('open'); menuButton.setAttribute('aria-expanded', String(open)); });
sidebar.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
document.addEventListener('click', event => { if (!sidebar.contains(event.target) && !menuButton.contains(event.target)) closeMenu(); });
document.addEventListener('keydown', event => { if (event.key === 'Escape' && sidebar.classList.contains('open')) { closeMenu(); menuButton.focus(); } });
const nodeDetails = {
  report: ['Event：先說清楚這份情資的來龍去脈。', 'Event 是 MISP 的分享單位，記錄資訊標題、日期、威脅等級、分析狀態與分發範圍。把線索放進同一個 Event，表示它們來自同一次觀察或報告，不代表彼此之間都已證實有關。'],
  actor: ['Galaxy：把行為對應到共同語言。', '圖中掛上的 ATT&CK「Phishing - T1566」讓讀者知道這是什麼樣的手法。Galaxy 提供分類脈絡，不等於歸因；把事件連到某個真實組織，需要額外證據。'],
  malware: ['Object：把會一起出現的欄位綁在一起。', 'domain-ip Object 表示「這個網域在這段期間解析到這個 IP」。用 Object 保留欄位之間的關係，比兩個孤立的 Attribute 更能讓接收方理解你看到了什麼。'],
  domain: ['Attribute：先決定它能不能拿去偵測。', 'login.example 是保留作為範例的網域。to_ids 決定它是否會被匯出給 IDS／SIEM 使用；只是脈絡、尚未查證或容易誤判的資料，應保持關閉，避免夥伴照單全收地封鎖。']
};
document.querySelectorAll('[data-node]').forEach(button => button.addEventListener('click', () => {
  document.querySelectorAll('[data-node]').forEach(node => { node.classList.toggle('selected', node === button); node.setAttribute('aria-pressed', String(node === button)); });
  const [title, description] = nodeDetails[button.dataset.node];
  document.getElementById('node-title').textContent = title;
  document.getElementById('node-description').textContent = description;
}));
const sections = [...document.querySelectorAll('.article-section')];
const tocLinks = [...document.querySelectorAll('.chapter-toc > a')];
let scrollPending = false;
function updateReading() {
  scrollPending = false;
  const article = document.querySelector('article');
  if (!article) return;
  const active = [...sections].reverse().find(section => section.getBoundingClientRect().top < 180) || sections[0];
  tocLinks.forEach(link => { const current = active && link.hash === '#' + active.id; link.classList.toggle('active', current); if (current) link.setAttribute('aria-current', 'location'); else link.removeAttribute('aria-current'); });
  const start = article.getBoundingClientRect().top + window.scrollY;
  const end = start + article.offsetHeight - window.innerHeight;
  const progress = Math.round(Math.max(0, Math.min(1, (window.scrollY - start) / Math.max(1, end - start))) * 100);
  const progressText = document.getElementById('progress-text');
  if (progressText) { progressText.textContent = progress + '%'; document.getElementById('progress-bar').style.width = progress + '%'; }
}
window.addEventListener('scroll', () => { if (!scrollPending) { scrollPending = true; requestAnimationFrame(updateReading); } }, { passive: true });
window.addEventListener('resize', updateReading);
updateReading();
const dialog = document.getElementById('search-dialog');
const input = document.getElementById('search-input');
const results = document.getElementById('search-results');
const status = document.getElementById('search-status');
const prefix = document.body.dataset.prefix || '';
let searchIndex = null;
let loading = false;
async function loadSearch() {
  if (searchIndex || loading) return;
  loading = true; status.textContent = '正在載入章節索引…';
  try {
    const response = await fetch(prefix + 'assets/search-index.json');
    if (!response.ok) throw new Error('Index unavailable');
    searchIndex = await response.json(); search();
  } catch {
    status.textContent = '目前無法載入搜尋。請使用章節目錄，或關閉搜尋後重試。';
  } finally { loading = false; }
}
function search() {
  if (!searchIndex) return;
  const query = input.value.trim().toLocaleLowerCase();
  const terms = query.split(/\s+/).filter(Boolean);
  const matches = searchIndex.filter(item => terms.every(term => (item.title + item.text).toLocaleLowerCase().includes(term)));
  results.replaceChildren();
  status.textContent = query ? (matches.length ? `找到 ${matches.length} 個相關章節` : '沒有找到相關章節。試試「Docker」、「to_ids」或「備份」。') : '搜尋全手冊，或直接選擇一個章節。';
  for (const item of matches) {
    const li = document.createElement('li'); const a = document.createElement('a'); const detail = document.createElement('small');
    a.href = prefix + item.url; a.append(document.createTextNode(item.title));
    const matchAt = query ? item.text.toLocaleLowerCase().indexOf(terms[0]) : 0;
    const start = Math.max(0, matchAt - 20);
    detail.textContent = (start ? '…' : '') + item.text.slice(start, start + 95) + '…';
    a.append(detail); li.append(a); results.append(li);
  }
}
function openSearch() { closeMenu(); dialog.showModal(); if (searchIndex) search(); else loadSearch(); input.focus(); }
document.querySelector('.search-trigger').addEventListener('click', openSearch);
document.getElementById('close-search').addEventListener('click', () => dialog.close());
input.addEventListener('input', search);
dialog.addEventListener('click', event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
document.addEventListener('keydown', event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !dialog.open && !event.target.closest('input,textarea,[contenteditable="true"]')) { event.preventDefault(); openSearch(); } });
document.querySelectorAll('.terminal:not([data-output])').forEach(terminal => {
  const code = terminal.querySelector('pre code');
  if (!code) return;
  const button = document.createElement('button'); button.type = 'button'; button.className = 'copy-code'; button.textContent = '複製'; button.setAttribute('aria-label', '複製此程式碼區塊');
  const label = terminal.querySelector('.terminal-title,.terminal-label');
  if (label) label.append(button); else terminal.prepend(button);
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(code.textContent); button.textContent = '已複製'; }
    catch { button.textContent = '請手動選取複製'; }
    setTimeout(() => { button.textContent = '複製'; }, 2200);
  });
});
