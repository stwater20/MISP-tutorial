#!/usr/bin/env python3
"""Create lab-only credentials; never overwrite existing configuration."""
import os
import secrets
import string
from pathlib import Path

root = Path(__file__).resolve().parent
p = root / '.env'
alnum = string.ascii_letters + string.digits


def token(n):
    return ''.join(secrets.choice(alnum) for _ in range(n))


values = {
    'MISP_HTTP_PORT': '18081',
    'ADMIN_EMAIL': 'admin@sectools-lab.test',
    'ADMIN_ORG': 'SecTools Lab',
    # MISP 密碼政策：至少 12 字元，含大小寫、數字與特殊字元。
    'ADMIN_PASSWORD': token(24) + 'a9Z!',
    # MISP 授權金鑰（Auth key）固定 40 個英數字元。
    'ADMIN_KEY': token(40),
    'ENCRYPTION_KEY': token(32),
    'GPG_PASSPHRASE': token(32),
    'MYSQL_PASSWORD': token(32),
    'MYSQL_ROOT_PASSWORD': token(32),
    'REDIS_PASSWORD': token(32),
    'SUPERVISOR_PASSWORD': token(32),
}
try:
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    raise SystemExit('.env already exists; kept unchanged.')
with os.fdopen(fd, 'w') as f:
    f.write('\n'.join(f'{k}={v}' for k, v in values.items()) + '\n')
print('Created lab/.env with unique secrets (mode 0600). Values are not printed.')
