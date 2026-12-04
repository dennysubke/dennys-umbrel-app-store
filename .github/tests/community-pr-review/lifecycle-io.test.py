"""Exercise the real shell transfer helpers without a Docker daemon.

The Docker adapter models the CI failure: exec sees files on OS-created mounts;
the archive/cp API sees only the underlying root filesystem. This tests the
transport, not an actual systemd boot or application lifecycle.
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class LifecycleTransportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.runtime = self.root / 'mounted'
        (self.runtime / 'tmp').mkdir(parents=True)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.program('docker', '''#!/usr/bin/env python3
import os, subprocess, sys
from pathlib import Path
args = sys.argv[1:]
if args[0] == 'cp':
    # There is no file in Docker's backing rootfs at this mount-covered path.
    print('Could not find the file in container backing filesystem', file=sys.stderr)
    raise SystemExit(1)
assert args.pop(0) == 'exec'
if args[0] == '-i':
    args.pop(0)
assert args.pop(0) == 'disposable-test-host'
root = Path(os.environ['FAKE_MOUNT_NAMESPACE'])
args = [str(root / arg.lstrip('/')) if arg.startswith('/') else arg for arg in args]
os.environ['TMPDIR'] = str(root / 'tmp')
raise SystemExit(subprocess.run(args).returncode)
''')
        self.program('umbreld', '''#!/usr/bin/env python3
import json, os, stat, sys
assert sys.argv[1] == 'client'
if sys.argv[2] == 'fails.query':
    print('{"partial": true}')
    raise SystemExit(9)
assert sys.argv[2:] == ['apps.list.query']
data = json.dumps([{'id': 'denny-fixture', 'description': 'x' * 262144}]).encode()
# Model the CLI's observed immediate-exit truncation on a pipe, but not a file.
if not stat.S_ISREG(os.fstat(1).st_mode):
    data = data[:65536]
sys.stdout.buffer.write(data)
''')
        self.env = dict(os.environ, PATH=f'{self.bin}:{os.environ["PATH"]}',
                        FAKE_MOUNT_NAMESPACE=str(self.runtime))

    def program(self, name, source):
        path = self.bin / name
        path.write_text(source)
        path.chmod(0o700)

    def helper(self, name, *args, data=None):
        return subprocess.run(
            ['bash', '-euc', 'source "$1"; host_name=disposable-test-host; shift; "$@"',
             'sh', str(HERE / 'lifecycle-io.sh'), name, *args],
            input=data, capture_output=True, env=self.env, check=False,
        )

    def test_large_json_is_complete_in_the_running_mount_namespace(self):
        truncated = subprocess.run(
            ['docker', 'exec', 'disposable-test-host', 'umbreld', 'client', 'apps.list.query'],
            capture_output=True, env=self.env, check=True,
        )
        with self.assertRaises(json.JSONDecodeError):
            json.loads(truncated.stdout)
        result = self.helper('lifecycle_host_json', 'apps.list.query')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)[0]['description']), 262144)
        self.assertEqual(list((self.runtime / 'tmp').iterdir()), [])

    def test_binary_transfer_uses_live_mounts_in_both_directions(self):
        data = b'%PDF-fixture\n' + bytes(range(256)) * 1024
        path = '/tmp/probe with spaces.pdf'
        written = self.helper('lifecycle_host_write', path, data=data)
        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertEqual((self.runtime / path.lstrip('/')).read_bytes(), data)
        read = self.helper('lifecycle_host_read', path)
        self.assertEqual(read.returncode, 0, read.stderr)
        self.assertEqual(read.stdout, data)

    def test_failed_cli_does_not_publish_partial_json(self):
        result = self.helper('lifecycle_host_json', 'fails.query')
        self.assertEqual(result.returncode, 9)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(list((self.runtime / 'tmp').iterdir()), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
