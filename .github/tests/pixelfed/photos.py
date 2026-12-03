"""Fetch the fixed photographic fixtures distributed by scikit-image 0.25.2."""
import hashlib
import os
import urllib.request
from pathlib import Path

root = Path(os.environ['RUNNER_TEMP']) / 'pixelfed-test'
base = 'https://raw.githubusercontent.com/scikit-image/scikit-image/e8a42ba85aaf5fd9322ef9ca51bc21063b22fcae/skimage/data/'
photos = {
    'rocket.jpg': 'c2dd0de7c538df8d111e479619b129464d0269d0ae5fd18ca91d33a7fdfea95c',
    'moon.png': '78739619d11f7eb9c165bb5d2efd4772cee557812ec847532dbb1d92ef71f577',
    'hubble_deep_field.jpg': '3a19c5dd8a927a9334bb1229a6d63711b1c0c767fb27e2286e7c84a3e2c2f5f4',
    'astronaut.png': '88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5',
}
for name, digest in photos.items():
    with urllib.request.urlopen(base + name, timeout=30) as reply:
        data = reply.read()
    assert hashlib.sha256(data).hexdigest() == digest, name
    (root / name).write_bytes(data)
