#!/usr/bin/env python3
"""Test one-way MISP HTTPS sync and certificate replacement with fictional Events."""

import argparse
import signal
import time
from datetime import date
from uuid import uuid4

from peers import HERE, connect_peers, docker, isolated_peers, require

HOST = 'source.misp.test'
URL = f'https://{HOST}:8443'


def serve(source, leaf):
    expected = docker('exec', '-i', source.nginx, 'sh', '-s', '--', leaf,
                      data=(HERE / 'serve.sh').read_text()).stdout.strip()
    require(expected.startswith('serial='), 'The source did not select a certificate.')
    # Wait for nginx reload on the source before testing trust from the receiver.
    for _ in range(30):
        result = docker('exec', source.nginx, 'sh', '-c',
                        f'openssl s_client -connect 127.0.0.1:8443 -servername {HOST} '
                        '-verify_return_error -CAfile /tmp/tls-lab/ca.crt </dev/null 2>/dev/null'
                        ' | openssl x509 -noout -serial', check=False)
        if result.returncode == 0 and result.stdout.strip() == expected:
            return expected
        time.sleep(0.3)
    raise RuntimeError('nginx did not present the selected certificate.')


def trust_ca(source, receiver):
    ca = docker('exec', source.nginx, 'cat', '/tmp/tls-lab/ca.crt').stdout
    require(ca.startswith('-----BEGIN CERTIFICATE-----') and 'PRIVATE KEY' not in ca, 'Expected a public CA.')
    docker('exec', '-i', receiver.core, 'sh', '-ec',
           'cat > /usr/local/share/ca-certificates/misp-lab.crt && update-ca-certificates', data=ca)


def check_http_blocked(container, hostname):
    # Old nginx workers can still answer HTTP briefly during a graceful reload.
    for _ in range(20):
        http = docker('exec', container, 'curl', '-q', '--noproxy', '*', '-sSo', '/dev/null',
                      '--max-time', '5', '--write-out', '%{http_code}', f'http://{hostname}:8080/users/login')
        if http.stdout == '403':
            return
        time.sleep(0.25)
    raise RuntimeError(f'Expected HTTP 403 outside loopback. Received {http.stdout}.')


def create_event(source, level):
    body = {'uuid': str(uuid4()), 'date': date.today().isoformat(), 'analysis': 2, 'threat_level_id': 3,
            'info': f'TLS exercise level {level} v1', 'distribution': level,
            'Attribute': [{'type': 'domain', 'category': 'Network activity', 'to_ids': False,
                           'value': f'level-{level}.example'}]}
    event = source.api('/events/add', {'Event': body})['Event']
    source.api('/events/publish/' + event['id'], {})
    return event['uuid']


def events(peer, uuid, key=None):
    results = peer.api('/events/restSearch', {'uuid': uuid, 'returnFormat': 'json'}, key=key)['response']
    return [item['Event'] for item in results]


def host_org(peer, name):
    return next(row['Organisation'] for row in peer.api('/organisations/index/scope:all')
                if row['Organisation']['name'] == name)


def sync_key(source, receiver):
    roles = source.api('/roles/index')
    role = next(r['Role'] for r in roles if r['Role']['name'] == 'Sync user')
    partner = host_org(receiver, 'TLS Receiver')
    org = source.api('/admin/organisations/add', {'name': partner['name'], 'local': True,
                                                  'uuid': partner['uuid']})['Organisation']
    user = source.api('/admin/users/add', {'email': 'sync@receiver.test', 'org_id': org['id'],
                                          'role_id': role['id']})['User']
    return source.api('/auth_keys/add/' + user['id'], {'comment': 'TLS exercise',
                                                       'expiration': int(time.time()) + 3600})['AuthKey']


def configure(source, receiver, key):
    org = host_org(source, 'TLS Source')
    remote = receiver.api('/admin/organisations/add', {'name': org['name'], 'local': False,
                                                      'uuid': org['uuid']})['Organisation']
    peer = {'name': 'TLS Source', 'url': URL, 'remote_org_id': remote['id'], 'authkey': key,
            'pull': True, 'push': False, 'internal': False, 'self_signed': False}
    # 2.5.53 can fail to serialize its response after saving the row. Never POST twice.
    status = receiver.api('/servers/add', {'Server': peer}, status_only=True)
    require(status in (200, 201, 500), f'Adding the server returned HTTP {status}.')
    rows = receiver.api('/servers/index')
    require(len(rows) == 1, 'Expected one saved peer.')
    server = rows[0]['Server']
    require(server['url'] == URL and server['remote_org_id'] == remote['id']
            and server['pull'] and not server['push']
            and not server['internal'] and not server['self_signed'], 'Unexpected synchronization options.')
    print(f'POST /servers/add returned HTTP {status}. Read back one matching HTTPS peer, external Pull only.')
    return server['id']


def check_connection(receiver, server_id, expected_error=None):
    # An independent handshake gives more detail than MISP's generic connection status.
    probe = docker('exec', receiver.core, 'openssl', 's_client', '-brief', '-connect', HOST + ':8443',
                   '-servername', HOST, '-verify_hostname', HOST, '-verify_return_error', check=False)
    result = receiver.api('/servers/testConnection/' + server_id)
    if expected_error:
        require(probe.returncode != 0 and expected_error in probe.stderr and result['status'] == 2,
                'Expected both the TLS client and MISP to reject this certificate.')
        print(f'PASS OpenSSL: {expected_error}. MISP Test Connection status=2.')
    else:
        require(probe.returncode == 0 and result['status'] == 1 and result['post'] == 1
                and result['version'] == result['local_version'] == '2.5.53',
                'Expected certificate validation, version and POST checks to succeed.')
        print('PASS trusted chain and matching hostname. MISP 2.5.53 on both peers, connection=1, POST=1.')


def pull(receiver, server_id, expected_error=None):
    result = docker('exec', '-u', 'www-data', '-w', '/var/www/MISP/app', receiver.core,
                    'Console/cake', 'Server', 'pull', '1', server_id, 'full', check=False)
    if expected_error:
        require('ERROR: curl error 60' in result.stdout and expected_error in result.stdout
                and 'Pull completed.' not in result.stdout, 'Expected a certificate error during Pull.')
        print(f'PASS native Pull rejected the certificate (curl error 60, CLI exit {result.returncode}).')
    else:
        require(result.returncode == 0 and '1 events pulled, 0 events could not be pulled' in result.stdout,
                'Expected a single successful native Pull.')


def snapshot(peer, uuid, level, revision):
    matches = events(peer, uuid)
    require(len(matches) == 1, 'Expected one Event for this UUID.')
    event = matches[0]
    require(event['uuid'] == uuid and event['published'] and int(event['distribution']) == level
            and event['info'] == f'TLS exercise level 2 v{revision}'
            and any(attr['type'] == 'domain' and attr['value'] == 'level-2.example' for attr in event['Attribute']),
            'Unexpected Event content, publication or distribution.')
    return event


def exercise(source, receiver, key):
    shared = create_event(source, 2)
    private = create_event(source, 0)
    original = snapshot(source, shared, 2, 1)
    control = events(source, private)[0]
    require(control['published'] and int(control['distribution']) == 0 and len(events(source, shared, key)) == 1
            and not events(source, private, key), 'Unexpected Sync user visibility.')
    print('PASS two published source Events. Dedicated Sync user sees Distribution 2 only.')
    first = serve(source, 'first')
    check_http_blocked(source.core, 'misp-nginx')
    connect_peers(source, receiver)
    check_http_blocked(receiver.core, HOST)
    print('PASS plain HTTP returned 403 across the internal bridge.')
    server = configure(source, receiver, key)

    check_connection(receiver, server, 'unable to get local issuer certificate')
    pull(receiver, server, 'unable to get local issuer certificate')
    require(not events(receiver, shared) and not events(receiver, private), 'Unexpected initial delivery.')
    print('PASS untrusted issuer blocked Pull. Neither Event was imported.')

    trust_ca(source, receiver)
    check_connection(receiver, server)
    pull(receiver, server)
    before = snapshot(receiver, shared, 1, 1)
    require(not events(receiver, private), 'Private Event was imported.')
    print('PASS one Event arrived with the same UUID and domain, Distribution 2 to 1. Level 0 stayed out.')

    source.api('/events/edit/' + original['id'], {'Event': {'info': 'TLS exercise level 2 v2'}})
    source.api('/events/publish/' + original['id'], {})
    edited = snapshot(source, shared, 2, 2)
    require(int(edited['timestamp']) > int(original['timestamp']), 'Expected a newer source edit.')
    serve(source, 'mismatch')
    check_connection(receiver, server, 'hostname mismatch')
    pull(receiver, server, 'no alternative certificate subject name')
    old = snapshot(receiver, shared, 1, 1)
    require(old['id'] == before['id'] and not events(receiver, private), 'Unexpected change during rejection.')
    print('PASS wrong hostname blocked Pull. Source is at v2, receiver retained v1.')

    renewed = serve(source, 'renewed')
    require(renewed != first, 'The original certificate is still active.')
    check_connection(receiver, server)
    pull(receiver, server)
    after = snapshot(receiver, shared, 1, 2)
    require(after['id'] == before['id'] and not events(receiver, private), 'Unexpected final delivery.')
    print('PASS new certificate serial, same CA and hostname. Pull applied v2 to the same local ID.')
    print('PASS one copy of the shared UUID. The private Event is still absent.')


def main():
    with isolated_peers() as (source, receiver):
        key = sync_key(source, receiver)
        try:
            exercise(source, receiver, key['authkey_raw'])
        finally:
            source.api('/auth_keys/delete/' + key['id'], {})
            status = source.api('/servers/getVersion', key=key['authkey_raw'], status_only=True)
            require(status in (401, 403), 'Expected source to reject revoked key.')
            print(f'PASS revoked the temporary Sync key. Reuse returned HTTP {status}.')


def interrupt(signum, frame):
    raise KeyboardInterrupt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Starts two disposable Compose projects on your current Docker context. '
        'Use a local engine. Removes the exercise containers, volumes and networks on exit.'))
    parser.parse_args()
    signal.signal(signal.SIGTERM, interrupt)
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit('Interrupted. Check the printed project names if Docker was stopped.') from None
    except FileNotFoundError:
        raise SystemExit('Install Docker with Compose and run from a full checkout of the handbook.') from None
    except RuntimeError as error:
        raise SystemExit(f'Stopped. {error}') from None
