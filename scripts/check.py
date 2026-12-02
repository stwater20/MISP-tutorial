#!/usr/bin/env python3
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib
import json
ROOT=Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.links=[];self.canonical=[];self.h1=0;self.title=False;self.description=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.append(a['id'])
        if tag=='h1':self.h1+=1
        if tag=='title':self.title=True
        if tag=='meta' and a.get('name')=='description':self.description=bool(a.get('content'))
        if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
        for key in ('href','src'):
            if a.get(key):self.links.append(a[key])
files=[ROOT/'index.html',*(ROOT/'chapters').glob('*.html')]
parsed={}
for p in files:
    x=Page();x.feed(p.read_text());parsed[p.resolve()]=x
    assert x.h1==1,(p,'h1',x.h1)
    assert x.title and x.description,(p,'metadata')
    assert len(x.ids)==len(set(x.ids)),(p,'duplicate IDs')
    assert len(x.canonical)==1 and x.canonical[0].startswith('https://misp-zh.sectools.tw/'),(p,'canonical')
    s=p.read_text();assert '由 <a' in s and '維護' in s and 'https://www.misp-project.org/' in s,(p,'footer')
    assert (ROOT/'VERSION').read_text().strip() in s,(p,'version')
for p,x in parsed.items():
    for link in x.links:
        u=urlsplit(link)
        if u.scheme or u.netloc:continue
        dest=(p.parent/unquote(u.path)).resolve() if u.path else p
        if dest.is_dir():dest=dest/'index.html'
        assert dest.exists(),(p,link,'missing file')
        if u.fragment and dest in parsed:assert unquote(u.fragment) in parsed[dest].ids,(p,link,'missing anchor')
chapters = json.loads((ROOT/'content/chapters.json').read_text())
index = json.loads((ROOT/'assets/search-index.json').read_text())
expected = [f'chapters/{chapter["slug"]}.html' for chapter in chapters]
assert [chapter['url'] for chapter in index] == expected, 'Search chapters out of order or incomplete'
assert {p.relative_to(ROOT).as_posix() for p in files} == {'index.html', *expected}, 'Generated pages differ from chapter catalogue'
for chapter in index:
    page = parsed[(ROOT/chapter['url']).resolve()]
    anchors = [section['id'] for section in chapter['sections']]
    assert anchors and len(anchors) == len(set(anchors)), (chapter['url'], 'search anchors')
    assert set(anchors).issubset(page.ids), (chapter['url'], 'missing search anchor')
    assert all(section['title'] and section['text'] for section in chapter['sections']), (chapter['url'], 'empty search section')
# A published capture and its provenance should refer to the same bytes.
capture_dir = ROOT/'assets/screenshots'
manifest = json.loads((capture_dir/'manifest.json').read_text())
for screenshot in manifest['screenshots']:
    capture = capture_dir/screenshot['file']
    assert hashlib.sha256(capture.read_bytes()).hexdigest() == screenshot['sha256'], (capture, 'screenshot checksum')
# Secret values must never appear in published sources or content.
env=ROOT/'lab/.env'
if env.exists():
    secrets=[line.split('=',1)[1] for line in env.read_text().splitlines() if '=' in line and any(k in line.split('=',1)[0] for k in ('PASSWORD','TOKEN','KEY','PASSPHRASE'))]
    for p in [*files,*(ROOT/'content').glob('*.html'),*(ROOT/'verification').glob('*'),*(ROOT/'lab').glob('*.py'),*(ROOT/'lab').glob('*.json'),*(ROOT/'lab').glob('*.md'),ROOT/'README.md',ROOT/'assets/search-index.json']:
        for secret in secrets:assert secret not in p.read_text(),(p,'secret detected')
print(f'PASS: {len(files)} pages; local links, anchors, unique IDs, metadata, versions, footer and secret checks')
