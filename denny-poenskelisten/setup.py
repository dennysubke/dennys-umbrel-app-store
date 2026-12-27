"""Consume the fresh installation's single invitation through the native API."""
import http.client
import json
import os
import sqlite3
from pathlib import Path


def main():
    marker = Path('/state/.initial-setup')
    if not marker.exists():
        return
    with sqlite3.connect('file:/state/data.db?mode=ro', uri=True) as db:
        if db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            marker.unlink()
            return
        invites = db.execute('SELECT code FROM invites WHERE used=0 AND enabled=1 LIMIT 2').fetchall()
    if len(invites) != 1:
        raise SystemExit('Expected exactly one initial invitation')
    password = os.environ['INITIAL_PASSWORD'] + 'Aa7'
    data = dict(first_name='Local', last_name='Owner', email='admin@example.invalid',
                password=password, password_repeat=password, invite_code=invites[0][0])
    client = http.client.HTTPConnection('web', 8080, timeout=15)
    client.request('POST', '/api/open/users', json.dumps(data),
                   {'Content-Type': 'application/json', 'Origin': os.environ['SITE_ORIGIN']})
    response = client.getresponse()
    if response.status != 201:
        raise SystemExit(f'Initial registration failed (HTTP {response.status})')
    client.close()
    marker.unlink()


if __name__ == '__main__':
    main()
