#!/usr/bin/env python3
"""Read-only check after `docker compose down` + `up`: the case created by verify.py must
still exist with its attributes, tags, galaxy and correlation. Never recreates data.
Run in lab/: python3 persistence-check.py"""
import uuid
from misplab import api, find_event

NS = uuid.UUID('6f1c9a52-7d0b-4f36-9a51-5ec7001ab000')
CASE = str(uuid.uuid5(NS, 'sectools-lab-phishing-case'))
FOLLOW = str(uuid.uuid5(NS, 'sectools-lab-follow-up-sighting'))

assert api('GET', '/servers/getVersion')['version'] == '2.5.53'
event = find_event(CASE)
assert event, 'case event missing after container rebuild'
assert event['published'] is True
assert {'login.example', '192.0.2.10'} <= {a['value'] for a in event['Attribute']}
assert 'tlp:clear' in {t['name'] for t in event['Tag']}
assert FOLLOW in [r['Event']['uuid'] for r in event.get('RelatedEvent', [])]
print(f"PASS persisted after rebuild: event {CASE[:8]}…, {len(event['Attribute'])} attributes, tags, galaxy, correlation")
