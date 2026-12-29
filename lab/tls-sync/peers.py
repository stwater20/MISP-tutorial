"""Run two short-lived MISP labs on internal networks with no published ports."""

import json
import os
import secrets
import shutil
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def docker(*args, data=None, env=None, check=True):
    # Keep request bodies, credentials, Compose output and raw errors out of logs.
    result = subprocess.run(['docker', *args], input=data, env=env, text=True, capture_output=True)
    if check and result.returncode:
        action = args[0]
        if action == 'compose':
            action += ' ' + next(item for item in args if item in ('config', 'up', 'ps', 'down'))
        raise RuntimeError(f'Docker {action} failed (exit {result.returncode}).')
    return result


class Peer:
    def __init__(self, directory, project, name):
        self.project = project
        folder = Path(directory) / project
        folder.mkdir()
        for filename in ('init-env.py', 'compose.yaml'):
            shutil.copyfile(HERE.parent / filename, folder / filename)
        subprocess.run([sys.executable, str(folder / 'init-env.py')], check=True, capture_output=True)
        env_path = folder / '.env'
        values = dict(line.split('=', 1) for line in env_path.read_text().splitlines())
        values['ADMIN_ORG'] = name
        self.admin = values['ADMIN_KEY']
        env_path.write_text(''.join(f'{key}={value}\n' for key, value in values.items()))
        # Shell variables would otherwise take precedence over the new credentials.
        self.env = {k: v for k, v in os.environ.items() if k not in values and not k.startswith('COMPOSE_')}
        self.args = ['compose', '-p', project, '--env-file', str(env_path),
                     '-f', str(folder / 'compose.yaml'), '-f', str(HERE / 'compose.isolated.yaml')]

    def compose(self, *args):
        return docker(*self.args, *args, env=self.env).stdout

    def start(self, cleanup):
        print(f'Starting {self.project} ...', file=sys.stderr, flush=True)
        config = json.loads(self.compose('config', '--format', 'json'))
        require(config['name'] == self.project and config['networks']['default']['internal']
                and all(not s.get('ports') for s in config['services'].values()),
                'Use a current Compose release with !reset support. No host ports are allowed.')
        cleanup.callback(self.compose, 'down', '--volumes', '--timeout', '10')
        self.compose('up', '-d', '--wait', '--wait-timeout', '900')
        self.core = self.compose('ps', '-q', 'misp-core').strip()
        self.nginx = self.compose('ps', '-q', 'misp-nginx').strip()
        require(self.core and self.nginx, 'Could not identify both lab containers.')

    def api(self, path, body=None, *, key=None, status_only=False):
        # curl runs on the local loopback of this peer's own nginx container.
        request = f'header = "Authorization: {key or self.admin}"\n'
        if body is not None:
            request += 'data = ' + json.dumps(json.dumps(body)) + '\n'
        result = docker('exec', '-i', self.nginx, 'curl', '-q', '-sS', '--noproxy', '*',
                        '--max-time', '90', '-H', 'Accept: application/json', '-H', 'Content-Type: application/json',
                        '--config', '-', '-w', '\\n%{http_code}', 'http://127.0.0.1:8080' + path, data=request)
        payload, status = result.stdout.rsplit('\n', 1)
        if status_only:
            return int(status)
        require(status in ('200', '201'), f'{path} returned HTTP {status}.')
        return json.loads(payload)


def connect_peers(source, receiver):
    bridge = source.project.removesuffix('-source') + '-peers'
    docker('network', 'connect', '--alias', 'source.misp.test', bridge, source.nginx)
    docker('network', 'connect', bridge, receiver.core)


@contextmanager
def isolated_peers():
    docker('info', '--format', '{{.ServerVersion}}')
    base = 'sectools-misp-tls-' + secrets.token_hex(6)
    bridge = base + '-peers'
    with TemporaryDirectory(prefix=base + '-') as directory, ExitStack() as cleanup:
        source = Peer(directory, base + '-source', 'TLS Source')
        receiver = Peer(directory, base + '-receiver', 'TLS Receiver')
        docker('network', 'create', '--internal', bridge)
        cleanup.callback(docker, 'network', 'rm', bridge)
        for peer in (source, receiver):
            peer.start(cleanup)
        yield source, receiver
    for resource in ('container', 'volume', 'network'):
        flags = ['-a'] if resource == 'container' else []
        names = docker(resource, 'ls', *flags, '--format', '{{.Names}}' if flags else '{{.Name}}').stdout
        require(base not in names, f'Check leftover {resource} resources for {base}.')
    print('PASS removed both disposable projects, their volumes and all three networks.')
