#!/usr/bin/env python3
"""Validate page links, matched translations, and public artifact integrity."""

import hashlib
import json
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

from build import BASE, DATE, EDITIONS, PERSONAL, ROOT, VERSION, chapter_path

REPO = 'https://github.com/stwater20/MISP-tutorial'
POLICIES = ('privacy.html', 'disclaimer.html')


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.text = path.read_text()
        self.lang = ''
        self.ids = []
        self.links = []
        self.canonical = []
        self.alternates = {}
        self.switches = []
        self.search_indexes = []
        self.h1 = 0
        self.has_title = False
        self.has_description = False
        self.feed(self.text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids.append(attrs['id'])
        if tag == 'html':
            self.lang = attrs.get('lang')
        if tag == 'body':
            self.search_indexes.append(attrs.get('data-search-index'))
        if tag == 'h1':
            self.h1 += 1
        if tag == 'title':
            self.has_title = True
        if tag == 'meta' and attrs.get('name') == 'description':
            self.has_description = bool(attrs.get('content'))
        if tag == 'link':
            if attrs.get('rel') == 'canonical':
                self.canonical.append(attrs.get('href'))
            if attrs.get('rel') == 'alternate':
                assert attrs['hreflang'] not in self.alternates, (self.path, 'duplicate hreflang')
                self.alternates[attrs['hreflang']] = attrs['href']
        if tag == 'a' and 'data-language-switch' in attrs:
            self.switches.append((attrs['hreflang'], attrs['href']))
        for key in ('href', 'src'):
            if attrs.get(key):
                self.links.append(attrs[key])


def local_target(page, url):
    path = unquote(urlsplit(url).path)
    target = (page.parent / path).resolve() if path else page
    return target / 'index.html' if target.is_dir() else target


def check_links(parsed):
    for path, page in parsed.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = local_target(path, link)
            assert target.is_file(), (path, link, 'missing file')
            if url.fragment and target in parsed:
                assert unquote(url.fragment) in parsed[target].ids, (path, link, 'missing anchor')


def check_pages(parsed, page_names):
    for name in page_names:
        canonical = {
            edition.lang: f'{BASE}/{edition.path("" if name == "index.html" else name)}'
            for edition in EDITIONS
        }
        canonical['x-default'] = canonical['zh-Hant']
        for edition, other in (EDITIONS, EDITIONS[::-1]):
            path = ROOT / edition.path(name)
            page = parsed[path]
            assert page.lang == edition.lang, (path, 'language')
            assert page.h1 == 1 and page.has_title and page.has_description, (path, 'metadata')
            assert len(set(page.ids)) == len(page.ids), (path, 'duplicate IDs')
            assert page.canonical == [canonical[edition.lang]] and page.alternates == canonical, (path, 'language metadata')
            assert 'site-credit' in page.text and VERSION in page.text and 'https://www.misp-project.org/' in page.links, (path, 'footer')
            assert PERSONAL + ('en/' if edition.english else '') in page.links, (path, 'credit URL')
            assert len(page.switches) == 1, (path, 'language switch')
            target_language, switch = page.switches[0]
            assert target_language == other.lang and local_target(path, switch) == ROOT / other.path(name), (path, 'paired language link')
            assert len(page.search_indexes) == 1 and local_target(path, page.search_indexes[0]) == ROOT / edition.search_file, (path, 'search index URL')
            other_page = parsed[ROOT / other.path(name)]
            assert set(page.ids) == set(other_page.ids), (path, 'matching anchors')


def check_search(parsed, expected):
    indexed_anchors = {}
    for edition in EDITIONS:
        index = json.loads((ROOT / edition.search_file).read_text())
        assert [chapter['url'] for chapter in index] == expected, (edition.lang, 'search chapter order')
        for chapter in index:
            path = chapter['url']
            page = parsed[ROOT / edition.path(path)]
            sections = chapter['sections']
            anchors = [section['id'] for section in sections]
            assert anchors and len(anchors) == len(set(anchors)), (path, 'search anchors')
            assert set(anchors).issubset(page.ids), (path, 'missing search anchor')
            assert all(section['title'] and section['text'] for section in sections), (path, 'empty search section')
            if edition.english:
                assert anchors == indexed_anchors[path], (path, 'section order differs by language')
                assert all(not re.search(r'[\u4e00-\u9fff]', section['title']) for section in sections), (path, 'untranslated English heading')
            else:
                indexed_anchors[path] = anchors


def check_disclosures(parsed):
    disclosures = (
        'https://creativecommons.org/licenses/by-sa/4.0/',
        f'{REPO}/blob/main/LICENSE',
        f'{REPO}/blob/main/LICENSE-MIT',
    )
    for edition in EDITIONS:
        disclaimer = parsed[ROOT / edition.path('disclaimer.html')]
        privacy = parsed[ROOT / edition.path('privacy.html')]
        assert all(any(link.startswith(url) for link in disclaimer.links) for url in disclosures)
        assert 'localStorage' in privacy.text and 'mailto:ssc@sectools.tw' in privacy.links
    assert 'MIT License' in (ROOT / 'LICENSE-MIT').read_text()
    assert 'LICENSE-MIT' in (ROOT / 'LICENSE').read_text()


def check_evidence(parsed, chapters):
    """Check both editions against the original output, including line breaks."""
    for edition in EDITIONS:
        history = parsed[ROOT / edition.path('chapters/13-verification.html')]
        assert f'<h3>{VERSION} · {DATE}</h3>' in history.text, (history.path, 'missing release note')
        for chapter in chapters:
            page = parsed[ROOT / edition.path(chapter)]
            source = (edition.content / page.path.name).read_text()
            assert '{{evidence:' not in page.text, (page.path, 'unresolved evidence')
            for filename in re.findall(r'{{evidence:([a-z-]+\.txt)}}', source):
                output = (ROOT / 'verification' / filename).read_text()
                lines = '\n'.join(line.rstrip() for line in output.split('\n'))
                assert lines.strip() and f'<pre><code>{escape(lines)}</code></pre>' in page.text, (
                    page.path, filename, 'missing or unformatted evidence')


def check_screenshots():
    capture_dir = ROOT / 'assets/screenshots'
    manifest = json.loads((capture_dir / 'manifest.json').read_text())
    for screenshot in manifest['screenshots']:
        capture = capture_dir / screenshot['file']
        assert hashlib.sha256(capture.read_bytes()).hexdigest() == screenshot['sha256'], (capture, 'screenshot checksum')


def check_secrets(paths):
    env = ROOT / 'lab/.env'
    secrets = []
    for line in env.read_text().splitlines() if env.exists() else []:
        key, _, value = line.partition('=')
        if value and any(marker in key for marker in ('PASSWORD', 'TOKEN', 'KEY', 'PASSPHRASE')):
            secrets.append(value)
    sources = [
        *paths,
        *(ROOT / 'content').rglob('*.html'),
        *(ROOT / 'verification').glob('*'),
        *(path for path in (ROOT / 'lab').rglob('*') if path.suffix in {'.py', '.json', '.md', '.yaml', '.conf', '.sh'}),
        ROOT / 'README.md',
        *(ROOT / edition.search_file for edition in EDITIONS),
    ]
    for path in sources:
        text = path.read_text()
        assert not re.search(r'-----BEGIN [\w ]*PRIVATE KEY(?: BLOCK)?-----', text), (path, 'private key')
        assert not any(secret in text for secret in secrets), (path, 'secret detected')


def main():
    catalogue = json.loads((ROOT / 'content/chapters.json').read_text())
    expected = [chapter_path(chapter) for chapter in catalogue]
    page_names = ['index.html', *POLICIES, *expected]
    paths = {ROOT / edition.path(name) for edition in EDITIONS for name in page_names}
    generated_chapters = set((ROOT / 'chapters').glob('*.html')) | set((ROOT / 'en/chapters').glob('*.html'))
    assert generated_chapters == {ROOT / edition.path(name) for edition in EDITIONS for name in expected}
    parsed = {path: Page(path) for path in paths}
    check_pages(parsed, page_names)
    check_links(parsed)
    check_search(parsed, expected)
    check_disclosures(parsed)
    check_evidence(parsed, expected)
    check_screenshots()
    check_secrets(paths)
    print(f'PASS: {len(paths)} pages, matched translations and anchors, search indexes, privacy and licensing links, evidence, screenshots, and secret checks.')


if __name__ == '__main__':
    main()
