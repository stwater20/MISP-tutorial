#!/usr/bin/env python3
"""Prepare the fictional MISP-to-OpenCTI fixture and a temporary read-only key."""

import argparse
import os
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / '.env.bridge'
CASE = '99f6f54e-d6ce-5b2a-bea3-bdbf6fda1b87'
CASE_TITLE = 'SecTools Lab — 釣魚事件建模練習（虛構）'
TAG = 'sectools-opencti-lab'
NEGATIVE = 'SecTools Lab — Connector distribution control (fictional)'
CONTROL = str(uuid.uuid5(uuid.UUID(CASE), 'distribution-control'))


def settings():
    return dict(line.split('=', 1) for line in STATE.read_text().splitlines() if line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'replay', 'revoke'))
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT.parent))
    from misplab import BASE, api, find_event

    if args.action == 'revoke':
        if STATE.exists():
            key_id = int(settings()['BRIDGE_MISP_KEY_ID'])
            api('POST', f'/auth_keys/delete/{key_id}')
            STATE.unlink()
        print('Temporary Connector key revoked.')
        return

    if args.action == 'replay':
        if not STATE.exists():
            raise SystemExit('Run fixture.py prepare first.')
        values = settings()
        if not find_event(CASE, key=values['BRIDGE_MISP_KEY']):
            raise SystemExit('Connector key can no longer read the fixture. Revoke and prepare again.')
        values['BRIDGE_CONNECTOR_ID'] = str(uuid.uuid4())
        STATE.write_text(''.join(f'{key}={value}\n' for key, value in values.items()))
        print('New Connector identity set for a full replay of the same fixture.')
        return

    if STATE.exists():
        raise SystemExit('An existing exercise is active. Use replay or revoke to change it.')

    case = find_event(CASE)
    if not case or case['info'] != CASE_TITLE or int(case['distribution']) != 0:
        raise SystemExit('Run verify.py in the dedicated MISP lab first.')
    tags = api('GET', '/tags/index')['Tag']
    if isinstance(tags, dict):
        raise SystemExit('Unexpected list format from MISP.')
    if not any(tag.get('Tag', tag)['name'] == TAG for tag in tags):
        api('POST', '/tags/add', {'Tag': {'name': TAG, 'colour': '#087157', 'exportable': True}})

    control = find_event(CONTROL)
    if not control:
        control = api('POST', '/events/add', {'Event': {
            'uuid': CONTROL, 'info': NEGATIVE, 'date': '2026-11-27',
            'distribution': 1, 'threat_level_id': 3, 'analysis': 2,
            'Attribute': [{'type': 'domain', 'category': 'Network activity',
                           'value': 'distribution-control.example', 'to_ids': False}],
        }})['Event']

    for event in (case, control):
        tagged = TAG in {tag['name'] for tag in event.get('Tag') or []}
        if not tagged:
            result = api('POST', f"/events/addTag/{event['id']}", {'tag': TAG})
            if result.get('saved') is False:
                raise SystemExit('Could not attach the lab-only filter tag.')
        if not tagged or not event.get('published'):
            api('POST', f"/events/publish/{event['id']}")

    users = {row['User']['email']: row['User'] for row in api('GET', '/admin/users/index')}
    email = 'connector@sectools-lab.test'
    reader = users.get(email) or api('POST', '/admin/users/add', {
        'email': email, 'org_id': case['orgc_id'], 'role_id': 3,
    })['User']
    if int(reader['org_id']) != int(case['orgc_id']) or int(reader['role_id']) != 3:
        raise SystemExit('The lab Connector user has unexpected membership or role.')
    key = api('POST', f"/auth_keys/add/{reader['id']}", {
        'comment': 'Temporary read-only SecTools lab Connector', 'read_only': True,
        'expiration': int(time.time()) + 3600,
    })['AuthKey']
    try:
        secret = key['authkey_raw']
        visible = [find_event(event_uuid, key=secret) for event_uuid in (CASE, CONTROL)]
        if str(key.get('read_only')).lower() not in ('1', 'true') or not all(
            event and event['published'] and TAG in {tag['name'] for tag in event.get('Tag') or []}
            for event in visible
        ):
            raise SystemExit('The temporary read-only key could not see both published fixtures.')
        values = {
            'BRIDGE_MISP_KEY': secret, 'BRIDGE_MISP_KEY_ID': key['id'],
            'BRIDGE_CONNECTOR_ID': str(uuid.uuid4()), 'BRIDGE_MISP_REFERENCE_URL': BASE,
        }
        fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as state:
            state.write(''.join(f'{name}={value}\n' for name, value in values.items()))
    except BaseException:
        api('POST', f"/auth_keys/delete/{key['id']}")
        raise
    print('PASS MISP read-only key sees published 0 and 1 fixtures with the same lab tag.')
    print('Connector settings are stored in .env.bridge. Credentials are not printed.')


if __name__ == '__main__':
    main()
