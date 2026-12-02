#!/usr/bin/env python3
"""Start the local MISP lab and verify its browser entry point."""

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    compose = ['docker', 'compose', '--env-file', '.env', '-f', 'compose.yaml']
    try:
        subprocess.run(['docker', 'compose', 'version'], cwd=ROOT, check=True)
        subprocess.run(['docker', 'info', '--format', 'Docker Engine {{.ServerVersion}}'], cwd=ROOT, check=True)
        subprocess.run([sys.executable, str(ROOT / 'init-env.py'), '--keep-existing'], cwd=ROOT, check=True)
        subprocess.run([*compose, 'config', '--quiet'], cwd=ROOT, check=True)
        subprocess.run([*compose, 'up', '-d', '--wait', '--wait-timeout', '900'], cwd=ROOT, check=True)
        binding = subprocess.check_output([*compose, 'port', 'misp-nginx', '8080'], cwd=ROOT, text=True).strip()
    except FileNotFoundError:
        raise SystemExit('Docker was not found. Install Docker with Compose and start its engine.') from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(f'Lab startup stopped (exit {error.returncode}). Check Docker and the message above.') from None

    address = re.fullmatch(r'127\.0\.0\.1:(\d+)', binding)
    if not address:
        raise SystemExit('The MISP lab did not report the expected loopback-only port binding.')
    url = f'http://127.0.0.1:{address.group(1)}'
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(f'{url}/users/login', timeout=15) as response:
            if response.status != 200 or not response.geturl().endswith('/users/login'):
                raise SystemExit(f'Unexpected response from {url}/users/login.')
    except URLError:
        raise SystemExit(f'Containers are healthy, but {url}/users/login is unreachable from this machine.') from None

    print(f'Lab ready: {url}')
    print(f'Open {ROOT / ".env"} in a local editor for the administrator credentials.')
    print('To pause without deleting data, run: cd lab && docker compose stop')


if __name__ == '__main__':
    main()
