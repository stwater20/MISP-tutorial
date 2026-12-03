#!/usr/bin/env python3
"""Check the isolated MISP 3.0 upgrade rehearsal with fictional data."""

import argparse
import time
import uuid

from misplab import api, find_event

CASE = '99f6f54e-d6ce-5b2a-bea3-bdbf6fda1b87'
FOLLOW = '91201a08-fffe-5d52-8548-deba87937598'
QUEUES = ('default', 'prio', 'email', 'cache', 'update', 'scheduler')
TITLE = 'SecTools Lab - 3.0 background publication (fictional)'
DOMAIN = 'migration-worker.example'
EXPECTED_ATTRIBUTES = {
    ('domain', 'login.example', False),
    ('ip-dst', '192.0.2.10', True),
    ('email-src', 'billing@login.example', False),
    ('sha256', '0' * 60 + '5ec7', True),
}


def check_migrated_case():
    assert api('GET', '/servers/getVersion')['version'] == '3.0.0', 'Expected the isolated 3.0 lab'
    event = find_event(CASE)
    assert event and event['published'] and int(event['distribution']) == 0, 'Migrated fixture missing'
    attributes = event['Attribute']
    assert len(attributes) == 4
    assert {(a['type'], a['value'], a['to_ids']) for a in attributes} == EXPECTED_ATTRIBUTES
    assert [item['name'] for item in event['Object']] == ['domain-ip']
    assert {(a['type'], a['value'], a['to_ids']) for a in event['Object'][0]['Attribute']} == {
        ('domain', 'login.example', False), ('ip-dst', '192.0.2.10', True),
    }
    assert 'tlp:clear' in {tag['name'] for tag in event['Tag']}
    print('PASS MISP 3.0 API read-back: migrated Event, four direct Attributes, two Object Attributes and TLP:CLEAR.')
    return event


def jobs_for(event_id):
    rows = api('GET', '/jobs/index/prio')
    return [
        row['Job'] for row in rows
        if row['Job']['job_type'] == 'publish_event' and row['Job']['job_input'] == f'Event ID: {event_id}'
    ]


def queue_publication(event_uuid):
    workers = api('GET', '/servers/getWorkers')
    assert workers['supervisord_status'] and not workers['prio']['ok'], 'Start with the priority worker stopped'
    assert workers['prio']['jobCount'] == 0, 'Expected an empty priority queue'
    assert find_event(event_uuid) is None, 'Start with a new test Event UUID'
    api('POST', '/events/add', {'Event': {
        'uuid': event_uuid, 'info': TITLE, 'distribution': 0,
        'threat_level_id': 3, 'analysis': 1, 'published': False,
        'Attribute': [{'type': 'domain', 'category': 'Network activity', 'value': DOMAIN, 'to_ids': False}],
    }})
    event = find_event(event_uuid)
    assert event and not event['published'] and event['Attribute'][0]['value'] == DOMAIN
    print('PASS MISP 3.0 API write/read: the new private Event is saved as a draft.')
    event_id = int(event['id'])
    result = api('POST', f'/events/publish/{event_id}', {})
    assert result.get('message') == 'Job queued', 'Publication was not queued'
    jobs = jobs_for(event_id)
    assert len(jobs) == 1 and jobs[0]['job_status'] == 'Waiting' and int(jobs[0]['progress']) == 0
    assert api('GET', '/servers/getWorkers')['prio']['jobCount'] == 1
    assert not find_event(event_uuid)['published'], 'The draft was published before the Worker started'
    print('PASS priority queue: publish_event is Waiting and its Event is still a draft.')


def check_publication(event_uuid):
    workers = api('GET', '/servers/getWorkers')
    failed = [queue for queue in QUEUES if not workers[queue]['ok']]
    assert workers['supervisord_status'] and not failed, f'Queues without a live Worker: {failed}'
    print('PASS Supervisor and MISP agree that the default, prio, email, cache, update and scheduler Workers are healthy.')

    event = find_event(event_uuid)
    assert event and event['info'] == TITLE, 'Publication fixture is missing'
    event_id = int(event['id'])
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        jobs = jobs_for(event_id)
        assert len(jobs) == 1, 'Expected one publication job for this Event'
        job = jobs[0]
        assert job['job_status'] != 'Failed' and int(job['status']) != 3, 'Publication job failed'
        if job['job_status'] == 'Completed' and int(job['status']) == 4 and int(job['progress']) == 100:
            break
        time.sleep(1)
    else:
        raise SystemExit('Timed out waiting for the priority Worker to complete the publication.')
    event = find_event(event_uuid)
    assert event['published'] and int(event['distribution']) == 0 and int(event['publish_timestamp']) > 0
    print('PASS priority Worker: the same job is Completed (100%) and the Event is published at Distribution 0.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['queue', 'complete', 'correlation'])
    parser.add_argument('event_uuid', nargs='?', type=uuid.UUID)
    args = parser.parse_args()
    if args.phase != 'correlation' and args.event_uuid is None:
        parser.error('queue and complete require the UUID of the new fictional Event')
    event = check_migrated_case()
    if args.phase == 'queue':
        queue_publication(str(args.event_uuid))
    elif args.phase == 'complete':
        check_publication(str(args.event_uuid))
    else:
        assert FOLLOW in {related['Event']['uuid'] for related in event.get('RelatedEvent', [])}
        print('PASS correlation: the migrated phishing Event links to its original follow-up through 192.0.2.10.')


if __name__ == '__main__':
    main()
