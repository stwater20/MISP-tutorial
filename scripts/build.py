#!/usr/bin/env python3
"""Build the static handbook using only public content and the standard library."""

import hashlib
import json
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://misp-zh.sectools.tw'
REPO = 'https://github.com/stwater20/MISP-tutorial'
OFFICIAL = 'https://www.misp-project.org/'
SITE = 'MISP 繁體中文實戰手冊'
PLATFORM = 'MISP 2.5.53'
DATE = '2026-12-02'
TESTED_DATE = '2026-11-27'
VERSION = (ROOT / 'VERSION').read_text().strip()
CHAPTERS = json.loads((ROOT / 'content/chapters.json').read_text())
CHAPTER_GROUPS = (
    ('setup', '入門與部署', ('理解', '建置')),
    ('analysis', '事件建模與分析', ('分析',)),
    ('integration', '資料整合與自動化', ('整合',)),
    ('operations', '分享安全與維運', ('維運',)),
    ('practice', '實作、驗證與查閱', ('實戰', '查閱')),
)
GROUPED = [
    (key, name, [chapter for chapter in CHAPTERS if chapter['group'] in groups])
    for key, name, groups in CHAPTER_GROUPS
]
assert {chapter['slug'] for _, _, chapters in GROUPED for chapter in chapters} == {
    chapter['slug'] for chapter in CHAPTERS
}
ASSET_VERSIONS = {
    name: hashlib.sha256((ROOT / 'assets' / name).read_bytes()).hexdigest()[:10]
    for name in ('style.css', 'app.js')
}
SECTION = re.compile(r'<section\b([^>]*)>(.*?)</section>', re.S)
HEADING = re.compile(r'<h2\b[^>]*>(.*?)</h2>', re.S)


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


def cta(where, target='https://sectools.tw/'):
    return (
        f'{target}?utm_source=misp-tutorial&amp;utm_medium=referral'
        f'&amp;utm_campaign=misp-handbook&amp;utm_content={where}'
    )


def structured(data):
    return json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')


def head(title, description, path, article=False, published=TESTED_DATE):
    url = BASE + path
    prefix = '../' if article else ''
    publisher = {'@type': 'Organization', 'name': 'SecTools.tw', 'url': 'https://sectools.tw/'}
    schema = {
        '@context': 'https://schema.org',
        '@type': 'TechArticle' if article else 'WebSite',
        'name': title,
        'headline': title,
        'description': description,
        'url': url,
        'inLanguage': 'zh-Hant',
        'publisher': publisher,
    }
    if article:
        schema.update(datePublished=published, dateModified=DATE, author=publisher, version=VERSION)
    return f'''<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{escape(title)}｜SecTools.tw</title>
  <meta name="description" content="{escape(description)}">
  <meta name="theme-color" content="#f7f9f6">
  <meta name="color-scheme" content="light">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{'article' if article else 'website'}">
  <meta property="og:locale" content="zh_TW">
  <meta property="og:site_name" content="{SITE}">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary">
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{prefix}assets/style.css?v={ASSET_VERSIONS['style.css']}">
  <script src="{prefix}assets/app.js?v={ASSET_VERSIONS['app.js']}" defer></script>
  <script type="application/ld+json">{structured(schema)}</script>
</head>
'''


def header(prefix, article=False):
    mobile_menu = '<button class="menu-toggle button secondary" type="button" aria-controls="mobile-chapters" aria-expanded="false" hidden>章節</button>' if article else ''
    return f'''<a class="skip-link" href="#main">跳至主要內容</a>
<header class="header">
  <div class="header-inner">
    <a class="brand" href="{prefix}index.html">
      <img src="{prefix}assets/favicon.svg" alt="" width="35" height="35">
      <span class="brand-title">MISP <span>實戰手冊</span></span>
    </a>
    <nav class="header-nav" aria-label="主要導覽">
      <a href="{prefix}index.html#roadmap">學習路線</a>
      <a href="{prefix}chapters/13-verification.html">實測紀錄</a>
      <a href="{prefix}chapters/14-official-reference.html">官方索引</a>
      <a href="{prefix}index.html#about-sectools">關於 SecTools.tw</a>
    </nav>
    <div class="header-actions">
      <button class="search-trigger button secondary" type="button" aria-haspopup="dialog" hidden><span class="search-icon" aria-hidden="true"></span><span>搜尋</span><kbd>/</kbd></button>
{mobile_menu}
    </div>
  </div>
</header>'''


def sidebar(prefix, active):
    sections = []
    for _, name, chapters in GROUPED:
        links = []
        for chapter in chapters:
            slug = chapter['slug']
            current = ' aria-current="page"' if slug == active else ''
            links.append(f'''<a href="{prefix}{chapter_path(chapter)}"{current}>
  <span>{escape(chapter['short'])}</span><span class="sidebar-check" data-read-mark="{slug}" hidden aria-label="已讀">✓</span>
</a>''')
        sections.append(f'<div class="sidebar-group"><p>{name}</p>{"".join(links)}</div>')
    return f'<nav class="sidebar-nav" aria-label="手冊章節">{"".join(sections)}</nav>'


def footer(prefix):
    return f'''<footer class="site-footer">
  <div class="footer-inner">
    <div class="maintenance">
      <a class="brand" href="{prefix}index.html"><img src="{prefix}assets/favicon.svg" alt="" width="32" height="32"><span>{SITE}</span></a>
      <p>由 <a href="{cta('maintenance')}">SecTools.tw</a> 維護的獨立教學資源。<a href="{prefix}index.html#about-sectools">認識我們</a></p>
      <p><span class="footer-version">手冊 {VERSION}</span> · {PLATFORM} · 更新 <time datetime="{DATE}">{DATE}</time></p>
    </div>
    <nav class="footer-links" aria-label="維護與官方資源">
      <a href="{OFFICIAL}">MISP 官方網站</a>
      <a href="{prefix}chapters/14-official-reference.html">官方文件索引</a>
      <a href="{REPO}">手冊原始碼</a>
      <a href="{REPO}/issues">回報問題</a>
      <a href="{prefix}chapters/13-verification.html#release-history">更新紀錄</a>
      <a href="https://octi-zh.sectools.tw/">OpenCTI 姊妹手冊</a>
    </nav>
  </div>
</footer>'''


def search_dialog():
    return '''<dialog id="search-dialog" aria-labelledby="search-title">
  <div class="search-heading"><h2 id="search-title">搜尋手冊</h2><button class="button secondary" type="button" id="close-search" aria-label="關閉搜尋">✕</button></div>
  <label for="search-input">輸入關鍵字、指令或錯誤訊息</label>
  <input id="search-input" type="search" placeholder="例如 to_ids、Docker、備份" autocomplete="off">
  <div class="search-suggestions" aria-label="常用搜尋">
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


def pagination(index):
    previous = CHAPTERS[index - 1] if index else None
    following = CHAPTERS[index + 1] if index + 1 < len(CHAPTERS) else None
    prev_href, prev_label, prev_title = (
        (f'{previous["slug"]}.html', '上一章', previous['short']) if previous
        else ('../index.html', '返回', '手冊首頁')
    )
    next_href, next_label, next_title = (
        (f'{following["slug"]}.html', '下一章', following['short']) if following
        else ('../index.html#roadmap', '返回', '完整章節目錄')
    )
    return f'''<nav class="chapter-pagination" aria-label="章節翻頁">
  <a href="{prev_href}"><small>{prev_label}</small><strong>{escape(prev_title)}</strong></a>
  <a href="{next_href}"><small>{next_label}</small><strong>{escape(next_title)}</strong></a>
</nav>'''


def chapter_html(chapter, index, body, sections):
    slug = chapter['slug']
    title = escape(chapter['title'])
    description = escape(chapter['description'])
    outcome = escape(chapter['outcome'])
    prefix = '../'
    minutes = max(3, round(len(re.findall(r'[\u4e00-\u9fff]', plain(body))) / 300))
    toc = contents_links(sections)
    navigation = sidebar(prefix, slug)
    crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': SITE, 'item': BASE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': chapter['title'], 'item': f'{BASE}/{chapter_path(chapter)}'},
    ]}
    published = DATE if slug == '14-official-reference' else TESTED_DATE
    return head(chapter['title'], chapter['description'], '/' + chapter_path(chapter), True, published) + f'''<body data-prefix="../" data-page="{slug}">
{header(prefix, article=True)}
<div class="mobile-chapters" id="mobile-chapters" hidden>{navigation}</div>
<div class="reading-shell">
  <aside class="sidebar">{navigation}<a class="sidebar-source" href="{cta('sidebar')}">SecTools.tw</a></aside>
  <main class="chapter-main" id="main">
    <div class="chapter-hero">
      <nav class="breadcrumbs" aria-label="麵包屑"><a href="../index.html">手冊首頁</a><span aria-hidden="true">/</span><a href="../index.html#roadmap">學習路線</a><span aria-hidden="true">/</span><span>{escape(chapter['group'])}</span></nav>
      <h1>{title}</h1>
      <p class="chapter-description">{description}</p>
      <div class="chapter-meta"><span>約 {minutes} 分鐘</span><a href="13-verification.html#tested-environment">實驗 {PLATFORM}</a><span data-read-mark="{slug}" hidden>✓ 已讀</span></div>
    </div>
    <details class="mobile-toc"><summary>本章目錄</summary><nav class="chapter-toc" aria-label="本章段落">{toc}</nav></details>
    <div class="chapter-outcome"><strong>讀完這一章，你可以</strong><p>{outcome}</p></div>
    <article>
      {body}
      <div class="chapter-completion" data-learning-controls hidden>
        <div><strong>章節完成</strong><p>學習紀錄儲存在目前瀏覽器。</p></div>
        <button class="button secondary" type="button" data-mark-read="{slug}" aria-pressed="false">標記已讀</button>
        <p class="learning-storage-note" data-storage-note role="status" hidden>無法儲存，重新整理後可能會遺失這次的紀錄。</p>
      </div>
      {pagination(index)}
    </article>
  </main>
  <aside class="toc-sidebar">
    <nav class="chapter-toc" aria-label="本章段落"><p>本章目錄</p>{toc}</nav>
    <div class="reading-progress" hidden><span>本章閱讀進度</span><strong id="progress-text">0%</strong><progress id="progress-bar" value="0" max="100" aria-label="本章閱讀進度">0%</progress></div>
  </aside>
</div>
{footer(prefix)}{search_dialog()}
<script type="application/ld+json">{structured(crumb)}</script>
</body>
</html>
'''


def task_card(symbol, tone, title, description, link, label):
    return f'''<a class="task-card" href="{link}">
  <span class="task-icon {tone}" aria-hidden="true">{symbol}</span>
  <h3>{title}</h3><p>{description}</p><span class="task-link">{label}</span>
</a>'''


def learning_paths():
    return '''<section class="home-section" id="intro" aria-labelledby="paths-title">
  <div class="section-heading"><h2 id="paths-title">依任務開始</h2><p>第一次接觸、已有環境，或正卡在某一步，都可以直接從需要的地方讀。</p></div>
  <div class="task-grid">''' + ''.join((
        task_card('▤', 'mint', '認識 MISP', '先看情資怎麼從一筆線索變成可以合作的事件。', 'chapters/00-introduction.html', '讀入門導讀'),
        task_card('›_', 'blue', '在本機架設', '用固定版本的 Docker Compose 啟動並驗收服務。', 'chapters/02-docker.html', '開始 Docker 部署'),
        task_card('◎', 'yellow', '建立並分享事件', '用虛構案例練習建模、關聯、標籤與分享範圍。', 'chapters/05-first-event.html', '建第一個事件'),
        task_card('⌕', 'violet', '排查問題', '從啟動、登入與背景工作一路查到資料品質。', 'chapters/11-troubleshooting.html', '打開查錯清單'),
    )) + '</div></section>'


def evidence_summary():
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
    <p class="eyebrow"><span class="eyebrow-mark" aria-hidden="true"></span>Docker 實驗紀錄</p>
    <h2 id="evidence-title">每個結果，都有證據可核對</h2>
    <p>對照登入、事件寫入、組織權限與資料庫還原的原始輸出。實驗環境、執行步驟和可下載範例都在驗證章。</p>
    <div class="evidence-actions">
      <a class="button primary" href="chapters/13-verification.html">查看實測與重現步驟</a>
      <a href="chapters/13-verification.html#ui-screenshots">看 MISP 實際介面</a>
    </div>
  </div>
  <figure class="terminal evidence-terminal" data-output>
    <figcaption class="terminal-title"><span>實際輸出摘錄</span><span>{PLATFORM} · <time datetime="{TESTED_DATE}">{TESTED_DATE}</time></span></figcaption>
    <pre><code>{''.join(lines)}</code></pre>
  </figure>
</section>'''


def group_catalogue():
    jumps = ''.join(f'<a href="#route-{key}">{name}</a>' for key, name, _ in GROUPED)
    groups = []
    for key, name, chapters in GROUPED:
        rows = []
        for chapter in chapters:
            slug = chapter['slug']
            rows.append(f'''<li><a class="route-row" href="{chapter_path(chapter)}">
  <span class="route-marker" aria-hidden="true"></span>
  <div><strong>{escape(chapter['short'])}</strong><p>{escape(chapter['description'])}</p></div>
  <span class="route-status" data-read-mark="{slug}" hidden>✓ 已讀</span>
</a></li>''')
        groups.append(f'<section class="route-group" id="route-{key}"><h3>{name}</h3><ul>{"".join(rows)}</ul></section>')
    return f'''<section class="home-section roadmap" id="roadmap" aria-labelledby="roadmap-title">
  <div class="section-heading"><h2 id="roadmap-title">學習路線</h2><p>共 {len(CHAPTERS)} 篇。從第一篇循序完成，或當成日常工作手冊查閱。</p></div>
  <div class="learning-summary" data-learning-controls hidden>
    <div><strong>我的進度</strong><span data-learning-count>0 / {len(CHAPTERS)} 章已讀</span><progress data-learning-bar value="0" max="{len(CHAPTERS)}" aria-label="已讀章節進度"></progress></div>
    <a class="button secondary" data-continue href="chapters/00-introduction.html">開始第一章</a>
    <p class="learning-storage-note" data-storage-note role="status" hidden>無法儲存，重新整理後可能會遺失這次的紀錄。</p>
  </div>
  <nav class="route-nav" aria-label="主題捷徑">{jumps}</nav>
  <div class="route-groups">{''.join(groups)}</div>
</section>'''


def about_sectools():
    return f'''<section class="home-section about-sectools" id="about-sectools" aria-labelledby="about-title">
  <div class="about-copy">
    <div class="about-brand"><img src="assets/favicon.svg" alt="" width="42" height="42"><h2 id="about-title">關於 SecTools.tw</h2></div>
    <p>SecTools.tw 是由資安研究者與學生共同維護的繁體中文資安網站。除了 MISP 和 OpenCTI 實戰手冊，也提供開源資安工具教學、事件分析文章與免費線上工具。</p>
    <a class="button secondary" href="{cta('about-home')}">造訪 SecTools.tw</a>
  </div>
  <nav class="about-links" aria-label="SecTools.tw 延伸資源">
    <a href="{cta('about-articles', 'https://sectools.tw/archives/category/knowledge-sharing')}"><strong>資安文章</strong><span>讀事件分析、技術觀點與工具教學。</span></a>
    <a href="{cta('about-toolkit', 'https://tools.sectools.tw/')}"><strong>資安工具箱</strong><span>擷取 IOC、拆解可疑網址，或比對檔案雜湊。</span></a>
    <a href="https://octi-zh.sectools.tw/"><strong>OpenCTI 實戰手冊</strong><span>接著練習知識圖譜、Connector 與情資分析。</span></a>
  </nav>
</section>'''


def home_html():
    hero = (ROOT / 'content/home-hero.html').read_text()
    return head(
        SITE + '：Docker 部署、事件建模與情資分享',
        'SecTools.tw 的 MISP 繁中手冊。從 Docker 安裝到 Distribution，搭配事件案例、段落搜尋與實際驗證紀錄。',
        '/',
    ) + f'''<body data-prefix="" data-page="home">
{header('')}
<main class="home-main" id="main">
  {hero}
  {learning_paths()}
  {evidence_summary()}
  {group_catalogue()}
  {about_sectools()}
</main>
{footer('')}{search_dialog()}
</body>
</html>
'''


def build():
    (ROOT / 'chapters').mkdir(exist_ok=True)
    search_index = []
    for index, chapter in enumerate(CHAPTERS):
        slug = chapter['slug']
        body = (ROOT / 'content' / f'{slug}.html').read_text()
        body = re.sub(
            r'\{\{evidence:([a-z-]+\.txt)\}\}',
            lambda match: escape((ROOT / 'verification' / match.group(1)).read_text()),
            body,
        )
        sections = list(chapter_sections(body))
        assert sections, f'Missing sections in {slug}'
        (ROOT / chapter_path(chapter)).write_text(chapter_html(chapter, index, body, sections))
        search_index.append({
            'url': chapter_path(chapter),
            'title': chapter['short'],
            'description': chapter['description'],
            'sections': [{'id': anchor, 'title': title, 'text': text} for anchor, title, text in sections],
        })
    (ROOT / 'index.html').write_text(home_html())
    (ROOT / 'assets/search-index.json').write_text(json.dumps(search_index, ensure_ascii=False, separators=(',', ':')))
    urls = [BASE + '/'] + [f'{BASE}/{chapter_path(chapter)}' for chapter in CHAPTERS]
    sitemap_entries = ''.join(f'<url><loc>{url}</loc><lastmod>{DATE}</lastmod></url>' for url in urls)
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap_entries}</urlset>\n',
    )
    (ROOT / 'robots.txt').write_text(
        'User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\n'
        f'Disallow: /verification/\nSitemap: {BASE}/sitemap.xml\n',
    )
    print(f'Built {len(CHAPTERS)} chapters + home, sitemap and search index; version {VERSION}')


if __name__ == '__main__':
    build()
