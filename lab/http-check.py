#!/usr/bin/env python3
"""Check homepage, password login (form + CSRF token) and the authenticated session.
Run in lab/: python3 http-check.py. Never prints the password, key or cookie values."""
import argparse
import html
import http.cookiejar
import re
import urllib.parse
import urllib.request
import json
from misplab import BASE, ENV, api, find_event

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--expect-version', default='2.5.53')
parser.add_argument('--event-uuid', help='Also open this Event page using the authenticated browser session.')
args = parser.parse_args()

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [('User-Agent', 'sectools-misp-lab-check')]

with opener.open(BASE + '/', timeout=30) as r:
    assert r.status == 200 and r.url.endswith('/users/login'), (r.status, r.url)
    page = r.read().decode()
print('PASS homepage: HTTP 200, unauthenticated visitor redirected to /users/login')

form = re.search(r'<form[^>]*id="UserLoginForm"[\s\S]*?</form>', page).group(0)
fields = {}
for tag in re.findall(r'<input[^>]+>', form):
    name = re.search(r'name="([^"]+)"', tag)
    value = re.search(r'value="([^"]*)"', tag)
    if name and 'type="hidden"' in tag:
        fields[name.group(1)] = value.group(1) if value else ''
assert any('_Token' in k for k in fields), 'CSRF token fields missing'
fields['data[User][email]'] = ENV['ADMIN_EMAIL']
fields['data[User][password]'] = ENV['ADMIN_PASSWORD']
with opener.open(BASE + '/users/login', urllib.parse.urlencode(fields).encode(), timeout=30) as r:
    assert '/users/login' not in r.url, 'login rejected'
print('PASS administrator password login: accepted with CSRF token; session value hidden')

req = urllib.request.Request(BASE + '/users/view/me.json', headers={'Accept': 'application/json'})
with opener.open(req, timeout=30) as r:
    me = json.loads(r.read())
assert me['User']['email'] == ENV['ADMIN_EMAIL']
print(f"PASS authenticated cookie session: {me['Role']['name']} / {me['Organisation']['name']}")

version = api('GET', '/servers/getVersion')
assert version['version'] == args.expect_version, version
print(f"PASS API auth key: MISP {version['version']}; perm_sync={version['perm_sync']}")

if args.event_uuid:
    event = find_event(args.event_uuid)
    assert event and event['uuid'] == args.event_uuid, 'Fixture missing'
    event_id = int(event['id'])
    with opener.open(f'{BASE}/events/view/{event_id}', timeout=30) as r:
        assert r.status == 200 and '/events/view/' in urllib.parse.urlsplit(r.url).path
        assert event['info'] in html.unescape(r.read().decode())
    with opener.open(f'{BASE}/css/bootstrap.css', timeout=30) as r:
        assert r.status == 200 and r.headers.get_content_type() == 'text/css' and r.read(1)
    print('PASS migrated Event page: authenticated HTML contains the case title; the stylesheet is served.')
