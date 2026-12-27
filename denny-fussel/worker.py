"""Rebuild the private gallery only when the input changes."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def snapshot(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():
            continue
        stat = path.stat()
        digest.update(os.fsencode(path) + b'\0')
        digest.update(f'{stat.st_size}:{stat.st_mtime_ns}\n'.encode())
    return digest.digest()


def publish(root, build):
    site = Path(tempfile.mkdtemp(prefix='gallery-', dir=root))
    link = root / 'next'
    try:
        build(site)
        if not (site / 'index.html').is_file() or not (site / 'static/_gallery/data/site.json').is_file():
            raise ValueError('Incomplete gallery')
        link.unlink(missing_ok=True)
        link.symlink_to(site.name)
        link.replace(root / 'current')
    except Exception:
        shutil.rmtree(site)
        raise
    for old in root.glob('gallery-*'):
        if old != site and not old.is_symlink() and old.is_dir():
            shutil.rmtree(old)


def refresh(folder, root, previous, build):
    current = snapshot(folder)
    if current != previous:
        publish(root, build)
    return current


def generate(site):
    subprocess.run(['/start.sh'], env=dict(os.environ, OUTPUT_PATH=str(site)),
                   stdout=subprocess.DEVNULL, check=True)


if __name__ == '__main__':
    os.umask(0o077)
    previous = None
    while True:
        try:
            previous = refresh(Path('/input'), Path('/output'), previous, generate)
            Path('/tmp/ready').touch()
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            Path('/tmp/ready').unlink(missing_ok=True)
            print('Gallery update failed:', type(error).__name__, flush=True)
        time.sleep(300)
