#!/usr/bin/env python3
"""Build both static handbook editions using public source files."""

import hashlib
import json
import re
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from posixpath import dirname, relpath

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://misp-zh.sectools.tw'
REPO = 'https://github.com/stwater20/MISP-tutorial'
OFFICIAL = 'https://www.misp-project.org/'
PERSONAL = 'https://stwater20.github.io/'
PLATFORM = 'MISP 2.5.53'
DATE = '2026-12-29'
TESTED_DATE = '2026-11-27'
BILINGUAL_RELEASE_DATE = '2026-12-02'
VERSION = (ROOT / 'VERSION').read_text().strip()
CHAPTER_GROUPS = (
    ('setup', '入門與部署', 'Getting started and deployment', ('理解', '建置'), ('Foundations', 'Deployment')),
    ('analysis', '事件建模與分析', 'Event modeling and analysis', ('分析',), ('Analysis',)),
    ('integration', '資料整合與自動化', 'Integration and automation', ('整合',), ('Integration',)),
    ('operations', '分享安全與維運', 'Sharing and operations', ('維運',), ('Operations',)),
    ('practice', '實作、驗證與查閱', 'Practice, evidence, and reference', ('實戰', '查閱'), ('Practice', 'Reference')),
)
ASSET_VERSIONS = {
    name: hashlib.sha256((ROOT / 'assets' / name).read_bytes()).hexdigest()[:10]
    for name in ('style.css', 'app.js')
}
SECTION = re.compile(r'<section\b([^>]*)>(.*?)</section>', re.S)
HEADING = re.compile(r'<h2\b[^>]*>(.*?)</h2>', re.S)


@dataclass(frozen=True)
class Edition:
    lang: str
    directory: str

    @property
    def english(self):
        return self.lang == 'en'

    def t(self, zh, en):
        return en if self.english else zh

    @property
    def name(self):
        return self.t('MISP 繁體中文實戰手冊', 'MISP Hands-on Handbook')

    @property
    def content(self):
        return ROOT / 'content' / self.directory

    @property
    def search_file(self):
        return self.t('assets/search-index.json', 'assets/search-index.en.json')

    def path(self, page=''):
        return self.directory + page


ZH = Edition('zh-Hant', '')
EN = Edition('en', 'en/')
EDITIONS = (ZH, EN)


class Plain(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(html):
    parser = Plain()
    parser.feed(html)
    return ' '.join(' '.join(parser.parts).split())


def chapter_path(chapter):
    return f'chapters/{chapter["slug"]}.html'


def relative(page, destination):
    return relpath(destination, dirname(page) or '.')


def cta(where, target='https://sectools.tw/'):
    return (
        f'{target}?utm_source=misp-tutorial&amp;utm_medium=referral'
        f'&amp;utm_campaign=misp-handbook&amp;utm_content={where}'
    )


def structured(data):
    return json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')


def alternate_urls(page):
    page = '' if page == 'index.html' else page
    return {edition.lang: f'{BASE}/{edition.path(page)}' for edition in EDITIONS}


SUPPORT_STYLE = """<style>
@media (max-width: 400px) { .evidence-actions .button { white-space: normal; text-align: center; } }
/* SecTools.tw support */
.st-support { display: flex; align-items: center; box-sizing: border-box; width: 100%; padding: 14px 0 0; justify-content: flex-start; }
.st-support a.st-coffee {
  display: inline-flex; align-items: center; justify-content: center;
  box-sizing: border-box; max-width: 100%; width: fit-content; min-height: 44px;
  padding: 8px; gap: 6px; border: 0; border-radius: 4px;
  background: transparent; color: inherit; text-decoration: none; text-transform: none;
  font: 500 14px/1.4 system-ui, sans-serif; letter-spacing: normal; white-space: nowrap;
}
.st-support a.st-coffee svg { flex: none; width: 16px; height: 16px; fill: none; stroke: currentColor; }
.st-support a.st-coffee span { font: inherit; color: inherit; letter-spacing: inherit; }
.st-support a.st-coffee:hover { background: transparent; color: inherit; text-decoration: underline; text-underline-offset: 3px; }
.st-support a.st-coffee:focus-visible { outline: 2px solid currentColor; outline-offset: 4px; }
@media print { .st-support, a.st-coffee { display: none; } }
</style>"""

def head(edition, page, title, description, article=False, published=DATE, policy=False):
    t = edition.t
    path = edition.path(page)
    asset = relative(path, 'assets')
    translations = alternate_urls(page)
    url = translations[edition.lang]
    alternates = '\n  '.join(
        f'<link rel="alternate" hreflang="{lang}" href="{href}">'
        for lang, href in (*translations.items(), ('x-default', translations[ZH.lang]))
    )
    publisher = {'@type': 'Organization', 'name': 'SecTools.tw', 'url': 'https://sectools.tw/'}
    schema = {
        '@context': 'https://schema.org',
        '@type': 'TechArticle' if article else 'WebPage' if policy else 'WebSite',
        'name': title,
        'headline': title,
        'description': description,
        'url': url,
        'inLanguage': edition.lang,
        'publisher': publisher,
    }
    if article:
        schema.update(datePublished=published, dateModified=DATE, author=publisher, version=VERSION)
    return f'''<!doctype html>
<html lang="{edition.lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{escape(title)} | SecTools.tw</title>
  <meta name="description" content="{escape(description)}">
  <meta name="theme-color" content="#f7f9f6">
  <meta name="color-scheme" content="light">
  <link rel="canonical" href="{url}">
  {alternates}
  <meta property="og:type" content="{'article' if article else 'website'}">
  <meta property="og:locale" content="{t('zh_TW', 'en_US')}">
  <meta property="og:locale:alternate" content="{t('en_US', 'zh_TW')}">
  <meta property="og:site_name" content="{edition.name}">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary">
  <link rel="icon" href="{asset}/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{asset}/style.css?v={ASSET_VERSIONS['style.css']}">
  <script src="{asset}/app.js?v={ASSET_VERSIONS['app.js']}" defer></script>
  <script type="application/ld+json">{structured(schema)}</script>
{SUPPORT_STYLE if page == 'index.html' else ''}</head>
'''


def body_tag(edition, page, name):
    prefix = '../' if page.startswith('chapters/') else ''
    search = relative(edition.path(page), edition.search_file)
    return f'<body data-prefix="{prefix}" data-page="{name}" data-search-index="{search}">'


def header(edition, page, article=False):
    t = edition.t
    prefix = '../' if article else ''
    path = edition.path(page)
    other = ZH if edition.english else EN
    switch = relative(path, other.path(page))
    if page == 'index.html':
        switch = relative(path, other.directory or '.') + '/'
    icon = relative(path, 'assets/favicon.svg')
    menu = (
        f'<button class="menu-toggle button secondary" type="button" aria-controls="mobile-chapters" aria-expanded="false" hidden>{t("章節", "Chapters")}</button>'
        if article else ''
    )
    return f'''<a class="skip-link" href="#main">{t('跳至主要內容', 'Skip to content')}</a>
<header class="header">
  <div class="header-inner">
    <a class="brand" href="{prefix}index.html">
      <img src="{icon}" alt="" width="35" height="35">
      <span class="brand-title">MISP <span>{t('實戰手冊', 'Handbook')}</span></span>
    </a>
    <nav class="header-nav" aria-label="{t('主要導覽', 'Main navigation')}">
      <a href="{prefix}index.html#roadmap">{t('學習路線', 'Learning path')}</a>
      <a href="{prefix}chapters/13-verification.html">{t('實測紀錄', 'Test evidence')}</a>
      <a href="{prefix}chapters/14-official-reference.html">{t('官方索引', 'Reference')}</a>
      <a href="{prefix}index.html#about-sectools">{t('關於 SecTools.tw', 'About SecTools.tw')}</a>
    </nav>
    <div class="header-actions">
      <button class="search-trigger button secondary" type="button" aria-haspopup="dialog" hidden><span class="search-icon" aria-hidden="true"></span><span>{t('搜尋', 'Search')}</span><kbd>/</kbd></button>
      <a class="language-switch button secondary" href="{switch}" hreflang="{other.lang}" lang="{other.lang}" data-language-switch>{t('English', '繁中')}</a>
{menu}
    </div>
  </div>
</header>'''


def group_chapters(edition, chapters):
    grouped = [
        (key, edition.t(zh, en), [chapter for chapter in chapters if chapter['group'] in edition.t(zh_groups, en_groups)])
        for key, zh, en, zh_groups, en_groups in CHAPTER_GROUPS
    ]
    assert sorted(chapter['slug'] for _, _, group in grouped for chapter in group) == sorted(
        chapter['slug'] for chapter in chapters
    )
    return grouped


def sidebar(edition, grouped, active):
    t = edition.t
    sections = []
    for _, name, chapters in grouped:
        links = []
        for chapter in chapters:
            slug = chapter['slug']
            current = ' aria-current="page"' if slug == active else ''
            links.append(f'''<a href="{slug}.html"{current}>
  <span>{escape(chapter['short'])}</span><span class="sidebar-check" data-read-mark="{slug}" hidden aria-label="{t('已讀', 'Read')}">✓</span>
</a>''')
        sections.append(f'<div class="sidebar-group"><p>{name}</p>{"".join(links)}</div>')
    return f'<nav class="sidebar-nav" aria-label="{t("手冊章節", "Handbook chapters")}">{"".join(sections)}</nav>'


def footer(edition, page):
    t = edition.t
    support = f"""<div class="st-support"><a class="st-coffee" href="{t('https://sectools.tw/support', 'https://sectools.tw/en/support')}" target="_blank" rel="noopener noreferrer"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9h14v6a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6ZM17 10h2a3 3 0 0 1 0 6h-2M6 5V3m4 2V2m4 3V3"/></svg><span>{t('小額贊助', 'Donate')}</span></a></div>""" if page == 'index.html' else ''
    prefix = '../' if page.startswith('chapters/') else ''
    icon = relative(edition.path(page), 'assets/favicon.svg')
    org = f'<a href="{cta("maintenance")}">SecTools.tw</a>'
    about = f'<a href="{prefix}index.html#about-sectools">{t("認識我們", "About us")}</a>'
    name = t('<span lang="zh-Hant">陳勝舢 博士</span> <span lang="en">(Dr. Sheng-Shan Chen)</span>', 'Dr. Sheng-Shan Chen')
    author_url = PERSONAL + t('', 'en/')
    return f'''<footer class="site-footer">
  <div class="footer-inner">
    <div class="maintenance">
      <a class="brand" href="{prefix}index.html"><img src="{icon}" alt="" width="32" height="32"><span>{edition.name}</span></a>
      <p>{t(f'由 {org} 維護的獨立教學資源。{about}', f'An independent educational resource maintained by {org}. {about}')}</p>
      <p class="site-credit">{t('網站策劃', 'Site planning')} <a href="{author_url}">{name}</a></p>
      <p><span class="footer-version">{t('手冊', 'Handbook')} {VERSION}</span> · {PLATFORM} · {t('更新', 'Updated')} <time datetime="{DATE}">{DATE}</time></p>{support}
    </div>
    <nav class="footer-links" aria-label="{t('維護與官方資源', 'Project and official resources')}">
      <a href="{OFFICIAL}">{t('MISP 官方網站', 'Official MISP website')}</a>
      <a href="{prefix}chapters/14-official-reference.html">{t('官方文件索引', 'Official documentation index')}</a>
      <a href="{REPO}">{t('手冊原始碼', 'Handbook source')}</a>
      <a href="{REPO}/issues">{t('回報問題', 'Report an issue')}</a>
      <a href="{prefix}chapters/13-verification.html#release-history">{t('更新紀錄', 'Release history')}</a>
      <a href="https://octi-zh.sectools.tw/">{t('OpenCTI 姊妹手冊', 'OpenCTI handbook (Chinese)')}</a>
      <a href="{prefix}privacy.html">{t('隱私權政策', 'Privacy policy')}</a>
      <a href="{prefix}disclaimer.html">{t('網站聲明與授權', 'Disclaimer and licensing')}</a>
    </nav>
  </div>
</footer>'''


def search_dialog(edition):
    t = edition.t
    return f'''<dialog id="search-dialog" aria-labelledby="search-title">
  <div class="search-heading"><h2 id="search-title">{t('搜尋手冊', 'Search the handbook')}</h2><button class="button secondary" type="button" id="close-search" aria-label="{t('關閉搜尋', 'Close search')}">✕</button></div>
  <label for="search-input">{t('輸入關鍵字、指令或錯誤訊息', 'Enter a keyword, command, or error')}</label>
  <input id="search-input" type="search" placeholder="{t('例如 to_ids、Docker、備份', 'Try to_ids, Docker, or backup')}" autocomplete="off">
  <div class="search-suggestions" aria-label="{t('常用搜尋', 'Suggested searches')}">
    <button type="button" data-search-query="Docker">Docker</button>
    <button type="button" data-search-query="to_ids">to_ids</button>
    <button type="button" data-search-query="Sharing Group">Sharing Group</button>
    <button type="button" data-search-query="restSearch">restSearch</button>
  </div>
  <p id="search-status" role="status"></p>
  <ul id="search-results"></ul>
</dialog>'''


def chapter_sections(body):
    for attrs, contents in SECTION.findall(body):
        anchor = re.search(r'\bid="([^"]+)"', attrs)
        heading = HEADING.search(contents)
        if anchor and heading:
            yield anchor.group(1), plain(heading.group(1)), plain(contents)


def contents_links(sections):
    return ''.join(f'<a href="#{escape(anchor)}">{escape(title)}</a>' for anchor, title, _ in sections)


def pagination(edition, index, chapters):
    t = edition.t
    previous = chapters[index - 1] if index else None
    following = chapters[index + 1] if index + 1 < len(chapters) else None
    prev_href, prev_label, prev_title = (
        (f'{previous["slug"]}.html', t('上一章', 'Previous chapter'), previous['short']) if previous
        else ('../index.html', t('返回', 'Back to'), t('手冊首頁', 'Handbook home'))
    )
    next_href, next_label, next_title = (
        (f'{following["slug"]}.html', t('下一章', 'Next chapter'), following['short']) if following
        else ('../index.html#roadmap', t('返回', 'Back to'), t('完整章節目錄', 'All chapters'))
    )
    return f'''<nav class="chapter-pagination" aria-label="{t('章節翻頁', 'Previous and next chapter')}">
  <a href="{prev_href}"><small>{prev_label}</small><strong>{escape(prev_title)}</strong></a>
  <a href="{next_href}"><small>{next_label}</small><strong>{escape(next_title)}</strong></a>
</nav>'''


def chapter_html(edition, chapter, index, chapters, grouped, body, sections):
    t = edition.t
    slug = chapter['slug']
    page = chapter_path(chapter)
    title = escape(chapter['title'])
    description = escape(chapter['description'])
    outcome = escape(chapter['outcome'])
    words = plain(re.sub(r'<pre\b[^>]*>.*?</pre>', '', body, flags=re.S))
    count = len(words.split()) if edition.english else len(re.findall(r'[\u4e00-\u9fff]', words))
    minutes = max(3, round(count / t(300, 215)))
    toc = contents_links(sections)
    navigation = sidebar(edition, grouped, slug)
    crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': edition.name, 'item': f'{BASE}/{edition.directory}'},
        {'@type': 'ListItem', 'position': 2, 'name': chapter['title'], 'item': f'{BASE}/{edition.path(page)}'},
    ]}
    published = BILINGUAL_RELEASE_DATE if edition.english or int(slug.split('-', 1)[0]) >= 14 else TESTED_DATE
    published = chapter.get('published', published)
    return head(edition, page, chapter['title'], chapter['description'], True, published) + f'''{body_tag(edition, page, slug)}
{header(edition, page, article=True)}
<div class="mobile-chapters" id="mobile-chapters" hidden>{navigation}</div>
<div class="reading-shell">
  <aside class="sidebar">{navigation}<a class="sidebar-source" href="{cta('sidebar')}">SecTools.tw</a></aside>
  <main class="chapter-main" id="main">
    <div class="chapter-hero">
      <nav class="breadcrumbs" aria-label="{t('麵包屑', 'Breadcrumbs')}"><a href="../index.html">{t('手冊首頁', 'Handbook home')}</a><span aria-hidden="true">/</span><a href="../index.html#roadmap">{t('學習路線', 'Learning path')}</a><span aria-hidden="true">/</span><span>{escape(chapter['group'])}</span></nav>
      <h1>{title}</h1>
      <p class="chapter-description">{description}</p>
      <div class="chapter-meta"><span>{t(f'約 {minutes} 分鐘', f'About {minutes} min')}</span><a href="13-verification.html#tested-environment">{t('實驗', 'Lab')} {PLATFORM}</a><span data-read-mark="{slug}" hidden>✓ {t('已讀', 'Read')}</span></div>
    </div>
    <details class="mobile-toc"><summary>{t('本章目錄', 'In this chapter')}</summary><nav class="chapter-toc" aria-label="{t('本章段落', 'Chapter sections')}">{toc}</nav></details>
    <div class="chapter-outcome"><strong>{t('讀完這一章，你可以', 'After this chapter, you can')}</strong><p>{outcome}</p></div>
    <article>
      {body}
      <div class="chapter-completion" data-learning-controls hidden>
        <div><strong>{t('章節完成', 'Chapter completion')}</strong><p>{t('學習紀錄儲存在目前瀏覽器。', 'Your reading progress is saved in this browser.')}</p></div>
        <button class="button secondary" type="button" data-mark-read="{slug}" aria-pressed="false">{t('標記已讀', 'Mark as read')}</button>
        {storage_note(edition)}
      </div>
      {pagination(edition, index, chapters)}
    </article>
  </main>
  <aside class="toc-sidebar">
    <nav class="chapter-toc" aria-label="{t('本章段落', 'Chapter sections')}"><p>{t('本章目錄', 'In this chapter')}</p>{toc}</nav>
    <div class="reading-progress" hidden><span>{t('本章閱讀進度', 'Reading progress')}</span><strong id="progress-text">0%</strong><progress id="progress-bar" value="0" max="100" aria-label="{t('本章閱讀進度', 'Reading progress')}">0%</progress></div>
  </aside>
</div>
{footer(edition, page)}{search_dialog(edition)}
<script type="application/ld+json">{structured(crumb)}</script>
</body>
</html>
'''


def storage_note(edition):
    message = edition.t(
        '無法儲存，重新整理後可能會遺失這次的紀錄。',
        'This browser blocked storage. Reloading may clear this session’s progress.',
    )
    return f'<p class="learning-storage-note" data-storage-note role="status" hidden>{message}</p>'


def task_card(symbol, tone, title, description, link, label):
    return f'''<a class="task-card" href="{link}">
  <span class="task-icon {tone}" aria-hidden="true">{symbol}</span>
  <h3>{title}</h3><p>{description}</p><span class="task-link">{label}</span>
</a>'''


def learning_paths(edition):
    t = edition.t
    cards = ''.join((
        task_card('▤', 'mint', t('認識 MISP', 'Get to know MISP'), t('先看情資怎麼從一筆線索變成可以合作的事件。', 'Turn an observation into an event that other analysts can use.'), 'chapters/00-introduction.html', t('讀入門導讀', 'Read the introduction')),
        task_card('›_', 'blue', t('在本機架設', 'Set up a local lab'), t('用固定版本的 Docker Compose 啟動並驗收服務。', 'Start the pinned Docker Compose stack and check each service.'), 'chapters/15-quickstart.html#one-click', t('開始 Docker 部署', 'Deploy with Docker')),
        task_card('◎', 'yellow', t('建立並分享事件', 'Build and share an event'), t('用虛構案例練習建模、關聯、標籤與分享範圍。', 'Use a fictional case to practice modeling, correlation, tags, and sharing.'), 'chapters/05-first-event.html', t('建第一個事件', 'Create your first event')),
        task_card('⌕', 'violet', t('排查問題', 'Troubleshoot an issue'), t('從啟動、登入與背景工作一路查到資料品質。', 'Check startup, login, background jobs, and data quality.'), 'chapters/11-troubleshooting.html', t('打開查錯清單', 'Use the checklist')),
    ))
    return f'''<section class="home-section" id="intro" aria-labelledby="paths-title">
  <div class="section-heading"><h2 id="paths-title">{t('依任務開始', 'Start with a task')}</h2><p>{t('第一次接觸、已有環境，或正卡在某一步，都可以直接從需要的地方讀。', 'Start where you need help, whether you are new to MISP or already running an instance.')}</p></div>
  <div class="task-grid">{cards}</div>
</section>'''


def evidence_summary(edition):
    t = edition.t
    lines = []
    for name, starts in (
        ('http.txt', ('PASS API auth key:',)),
        ('api-rerun.txt', ('PASS write/read:', 'PASS rerun:')),
        ('sharing.txt', ('PASS partner can read',)),
        ('backup.txt', ('PASS row counts match:',)),
    ):
        for line in (ROOT / 'verification' / name).read_text().splitlines():
            if line.startswith(starts):
                lines.append(f'<span><b>PASS</b>{escape(line[4:])}</span>')
    return f'''<section class="home-section evidence-panel" aria-labelledby="evidence-title">
  <div class="evidence-copy">
    <p class="eyebrow"><span class="eyebrow-mark" aria-hidden="true"></span>{t('Docker 實驗紀錄', 'Docker lab results')}</p>
    <h2 id="evidence-title">{t('每個結果，都有證據可核對', 'Check what the lab verified')}</h2>
    <p>{t('對照登入、事件寫入、組織權限與資料庫還原的原始輸出。實驗環境、執行步驟和可下載範例都在驗證章。', 'Compare the original output for login, event writes, organization permissions, and database restore. The evidence chapter includes the environment, steps, and downloads.')}</p>
    <div class="evidence-actions">
      <a class="button primary" href="chapters/13-verification.html">{t('查看實測與重現步驟', 'View evidence and reproduce the lab')}</a>
      <a href="chapters/13-verification.html#ui-screenshots">{t('看 MISP 實際介面', 'See MISP screenshots')}</a>
    </div>
  </div>
  <figure class="terminal evidence-terminal" data-output>
    <figcaption class="terminal-title"><span>{t('實際輸出摘錄', 'Recorded output excerpt')}</span><span>{PLATFORM} · <time datetime="{TESTED_DATE}">{TESTED_DATE}</time></span></figcaption>
    <pre><code>{''.join(lines)}</code></pre>
  </figure>
</section>'''


def group_catalogue(edition, chapters, grouped):
    t = edition.t
    count = len(chapters)
    jumps = ''.join(f'<a href="#route-{key}">{name}</a>' for key, name, _ in grouped)
    groups = []
    for key, name, chapter_group in grouped:
        rows = []
        for chapter in chapter_group:
            slug = chapter['slug']
            rows.append(f'''<li><a class="route-row" href="{chapter_path(chapter)}">
  <span class="route-marker" aria-hidden="true"></span>
  <div><strong>{escape(chapter['short'])}</strong><p>{escape(chapter['description'])}</p></div>
  <span class="route-status" data-read-mark="{slug}" hidden>✓ {t('已讀', 'Read')}</span>
</a></li>''')
        groups.append(f'<section class="route-group" id="route-{key}"><h3>{name}</h3><ul>{"".join(rows)}</ul></section>')
    return f'''<section class="home-section roadmap" id="roadmap" aria-labelledby="roadmap-title">
  <div class="section-heading"><h2 id="roadmap-title">{t('學習路線', 'Learning path')}</h2><p>{t(f'共 {count} 篇。從第一篇循序完成，或當成日常工作手冊查閱。', f'Read the {count} chapters in order or jump to a topic when you need it.')}</p></div>
  <div class="learning-summary" data-learning-controls hidden>
    <div><strong>{t('我的進度', 'My progress')}</strong><span data-learning-count>{t(f'0 / {count} 章已讀', f'0 / {count} chapters read')}</span><progress data-learning-bar value="0" max="{count}" aria-label="{t('已讀章節進度', 'Chapters read')}"></progress></div>
    <a class="button secondary" data-continue href="chapters/00-introduction.html">{t('開始第一章', 'Start the first chapter')}</a>
    {storage_note(edition)}
  </div>
  <nav class="route-nav" aria-label="{t('主題捷徑', 'Topic shortcuts')}">{jumps}</nav>
  <div class="route-groups">{''.join(groups)}</div>
</section>'''


def about_sectools(edition):
    t = edition.t
    icon = relative(edition.path('index.html'), 'assets/favicon.svg')
    return f'''<section class="home-section about-sectools" id="about-sectools" aria-labelledby="about-title">
  <div class="about-copy">
    <div class="about-brand"><img src="{icon}" alt="" width="42" height="42"><h2 id="about-title">{t('關於 SecTools.tw', 'About SecTools.tw')}</h2></div>
    <p>{t('SecTools.tw 是由資安研究者與學生共同維護的繁體中文資安網站。除了 MISP 和 OpenCTI 實戰手冊，也提供開源資安工具教學、事件分析文章與免費線上工具。', 'SecTools.tw is a Traditional Chinese cybersecurity site maintained by researchers and students. It publishes MISP and OpenCTI handbooks, open-source security tutorials, incident analysis, and free browser tools.')}</p>
    <a class="button secondary" href="{cta('about-home')}">{t('造訪 SecTools.tw', 'Visit SecTools.tw')}</a>
  </div>
  <nav class="about-links" aria-label="{t('SecTools.tw 延伸資源', 'More from SecTools.tw')}">
    <a href="{cta('about-articles', 'https://sectools.tw/archives/category/knowledge-sharing')}"><strong>{t('資安文章', 'Security articles (Chinese)')}</strong><span>{t('讀事件分析、技術觀點與工具教學。', 'Read incident analysis, technical perspectives, and tutorials.')}</span></a>
    <a href="{cta('about-toolkit', 'https://tools.sectools.tw/')}"><strong>{t('資安工具箱', 'Security toolkit')}</strong><span>{t('擷取 IOC、拆解可疑網址，或比對檔案雜湊。', 'Extract IOCs, inspect suspicious URLs, or compare file hashes.')}</span></a>
    <a href="https://octi-zh.sectools.tw/"><strong>{t('OpenCTI 實戰手冊', 'OpenCTI handbook (Chinese)')}</strong><span>{t('接著練習知識圖譜、Connector 與情資分析。', 'Explore knowledge graphs, connectors, and intelligence analysis.')}</span></a>
  </nav>
</section>'''


def home_html(edition, chapters, grouped):
    t = edition.t
    page = 'index.html'
    hero = (edition.content / 'home-hero.html').read_text()
    return head(
        edition, page,
        edition.name + t('：Docker 部署、事件建模與情資分享', ': Docker, Event Modeling, and Intelligence Sharing'),
        t(
            'SecTools.tw 的 MISP 繁中手冊。從 Docker 安裝到 Distribution，搭配事件案例、段落搜尋與實際驗證紀錄。',
            'The MISP handbook from SecTools.tw. Deploy a Docker lab, model a fictional Event, and verify who can receive it.',
        ),
    ) + f'''{body_tag(edition, page, 'home')}
{header(edition, page)}
<main class="home-main" id="main">
  {hero}
  {learning_paths(edition)}
  {evidence_summary(edition)}
  {group_catalogue(edition, chapters, grouped)}
  {about_sectools(edition)}
</main>
{footer(edition, page)}{search_dialog(edition)}
</body>
</html>
'''


def policy_html(edition, name, title, description):
    page, t = name + '.html', edition.t
    contents = (edition.content / page).read_text()
    return head(edition, page, title, description, policy=True) + f'''{body_tag(edition, page, name)}
{header(edition, page)}
<main class="policy-main" id="main">
  <a href="index.html">{t('手冊首頁', 'Handbook home')}</a>
  <h1>{title}</h1>
  <p class="caption">{t('更新', 'Updated')} <time datetime="{DATE}">{DATE}</time></p>
  <article>{contents}</article>
</main>
{footer(edition, page)}{search_dialog(edition)}
</body>
</html>
'''


def body_source(edition, slug):
    def embed_evidence(match):
        output = (ROOT / 'verification' / match.group(1)).read_text()
        return escape('\n'.join(line.rstrip() for line in output.split('\n')))

    body = (edition.content / f'{slug}.html').read_text()
    body = re.sub(r'\{\{evidence:([a-z-]+\.txt)\}\}', embed_evidence, body)
    if edition.english:
        body = re.sub(r'((?:href|src)=")\.\./(?=(?:assets|lab|verification)/)', r'\1../../', body)
    return body


def build_edition(edition, chapters):
    t = edition.t
    grouped = group_chapters(edition, chapters)
    (ROOT / edition.path('chapters')).mkdir(parents=True, exist_ok=True)
    search_index = []
    for index, chapter in enumerate(chapters):
        slug = chapter['slug']
        body = body_source(edition, slug)
        sections = list(chapter_sections(body))
        assert sections, f'Missing sections in {edition.lang}: {slug}'
        (ROOT / edition.path(chapter_path(chapter))).write_text(
            chapter_html(edition, chapter, index, chapters, grouped, body, sections)
        )
        search_index.append({
            'url': chapter_path(chapter),
            'title': chapter['short'],
            'description': chapter['description'],
            'sections': [{'id': anchor, 'title': title, 'text': text} for anchor, title, text in sections],
        })
    (ROOT / edition.path('index.html')).write_text(home_html(edition, chapters, grouped))
    for name, title, description in (
        ('privacy', t('隱私權政策', 'Privacy policy'), t('說明學習進度、搜尋、託管及外部連結如何處理資料。', 'How the handbook handles reading progress, search, hosting, and outbound links.')),
        ('disclaimer', t('網站聲明與授權', 'Disclaimer and licensing'), t('說明本站與 MISP Project 的關係、教學適用範圍與授權。', 'The handbook’s relationship to MISP, scope of testing, and licensing terms.')),
    ):
        (ROOT / edition.path(name + '.html')).write_text(policy_html(edition, name, title, description))
    (ROOT / edition.search_file).write_text(json.dumps(search_index, ensure_ascii=False, separators=(',', ':')))


def build():
    catalogs = [json.loads((edition.content / 'chapters.json').read_text()) for edition in EDITIONS]
    assert [chapter['slug'] for chapter in catalogs[0]] == [chapter['slug'] for chapter in catalogs[1]], 'Chapter slugs must match across editions'
    for edition, chapters in zip(EDITIONS, catalogs):
        build_edition(edition, chapters)
    pages = ['index.html', 'privacy.html', 'disclaimer.html'] + [chapter_path(chapter) for chapter in catalogs[0]]
    sitemap = []
    for page in pages:
        urls = alternate_urls(page)
        alternates = ''.join(
            f'<xhtml:link rel="alternate" hreflang="{lang}" href="{url}"/>'
            for lang, url in (*urls.items(), ('x-default', urls[ZH.lang]))
        )
        sitemap.extend(f'<url><loc>{url}</loc><lastmod>{DATE}</lastmod>{alternates}</url>' for url in urls.values())
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + '\n'.join(sitemap) + '\n</urlset>\n'
    )
    (ROOT / 'robots.txt').write_text(
        'User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\n'
        f'Disallow: /verification/\nSitemap: {BASE}/sitemap.xml\n',
    )
    print(f'Built {len(catalogs[0])} chapters per language, localized home and policy pages, search indexes, and sitemap. Version {VERSION}.')


if __name__ == '__main__':
    build()
