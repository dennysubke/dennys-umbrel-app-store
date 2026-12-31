import base64
import hashlib
import os
import secrets


def verifier(secret):
    if len(secret) < 8:
        raise ValueError('Missing installation password')
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac('sha256', secret.encode(), salt, 100000, 32)
    return '100000.' + '.'.join(base64.b64encode(x).decode() for x in (salt, derived))


if __name__ == '__main__':
    os.chown("/seed", 0, 0)
    os.chmod("/seed", 0o711)
    os.umask(0o077)
    temp = '/seed/' + secrets.token_hex(16)
    with open(temp, 'x', encoding='ascii') as out:
        out.write(verifier(os.environ['APP_PASSWORD']))
    os.chown(temp, 999, 999)
    os.replace(temp, '/seed/verifier')
