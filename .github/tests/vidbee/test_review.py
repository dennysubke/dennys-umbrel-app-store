"""Offline regression tests for the VidBee upgrade packaging and export helper."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "denny-vidbee"


class ComposeContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.services = yaml.safe_load((APP / "docker-compose.yml").read_text())["services"]

    def test_runtime_keeps_existing_download_and_history_mounts(self):
        api = self.services["api"]
        self.assertIn("${UMBREL_ROOT}/data/storage/downloads/vidbee:/data/downloads", api["volumes"])
        self.assertIn("${APP_DATA_DIR}/data:/data/vidbee", api["volumes"])
        self.assertEqual(api["environment"]["VIDBEE_HISTORY_STORE_PATH"], "/data/vidbee/vidbee.db")
        self.assertEqual(str(api["environment"]["VIDBEE_PERSIST_QUEUE"]), "1")

    def test_uid_transition_finishes_before_api_and_web(self):
        init = self.services["init_permissions"]
        self.assertEqual(init["user"], "0:0")
        self.assertEqual(init["network_mode"], "none")
        self.assertTrue(init["read_only"])
        self.assertEqual(init["image"], self.services["api"]["image"])
        self.assertEqual(self.services["api"]["depends_on"]["init_permissions"]["condition"], "service_completed_successfully")
        self.assertEqual(self.services["web"]["depends_on"]["api"]["condition"], "service_healthy")
        self.assertNotIn("user", self.services["api"])
        self.assertNotIn("network_mode", self.services["api"])

    def test_proxy_and_persistence(self):
        self.assertEqual(self.services["app_proxy"]["environment"]["PROXY_AUTH_ADD"], "true")
        self.assertEqual(self.services["web"]["environment"]["VIDBEE_API_URL_INTERNAL"], "http://api:3100")
        self.assertIn("${APP_DATA_DIR}/data:/app/.data", self.services["api"]["volumes"])
        self.assertEqual(self.services["app_proxy"]["environment"]["APP_PORT"], 3000)
        for service in self.services.values():
            self.assertNotIn("ports", service, "API and web must remain behind the Umbrel app proxy")

    def test_initializer_is_updated_before_start(self):
        # umbrelOS 2.0 copies hooks in pre-patch-update without envsubst.
        self.assertIn("${APP_DATA_DIR}/hooks/prepare-storage.sh:/prepare-storage.sh:ro", self.services["init_permissions"]["volumes"])
        subprocess.run(["sh", "-n", str(APP / "hooks/prepare-storage.sh")], check=True)
        result = subprocess.run(["sh", str(APP / "hooks/prepare-storage.sh"), "/", "/tmp/unused-vidbee-review"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)


class OwnershipPreparation(unittest.TestCase):
    def test_failed_chown_does_not_mark_migration_complete_and_retry_is_safe(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            chown = bin_dir / "chown"
            chown.write_text('#!/bin/sh\nexit "${VIDBEE_TEST_CHOWN_EXIT:-0}"\n')
            chown.chmod(0o755)
            downloads, data = root / "downloads", root / "data"
            env = {**os.environ, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}
            cmd = ["sh", str(APP / "hooks/prepare-storage.sh"), str(downloads), str(data)]
            failed = subprocess.run(cmd, env={**env, "VIDBEE_TEST_CHOWN_EXIT": "1"}, capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
            marker = data / ".umbrel-ownership-v1"
            self.assertFalse(marker.exists())
            subprocess.run(cmd, env=env, check=True)
            self.assertTrue(marker.exists())
            # A completed run does not repeat the expensive recursive chown.
            subprocess.run(cmd, env={**env, "VIDBEE_TEST_CHOWN_EXIT": "1"}, check=True)


class CaptureLegacyData(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.fixture = self.root / "container"
        self.fixture.mkdir()
        self.settings = self.fixture / "app/apps/api/.data"
        self.settings.mkdir(parents=True)
        (self.settings / "settings-files").mkdir()
        (self.settings / "settings-files/cookies.txt").write_text("private-test-cookie\n")
        (self.settings / "web-settings.json").write_text(json.dumps({"cookiesPath": "/app/apps/api/.data/settings-files/cookies.txt", "theme": "dark"}))
        for relative in ("data/vidbee", "data/downloads/.vidbee"):
            directory = self.fixture / relative
            directory.mkdir(parents=True)
            (directory / "fixture.db").write_bytes(b"opaque-test-database")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        docker = bin_dir / "docker"
        docker.write_text("""#!/usr/bin/env python3
import json, os, pathlib, shutil, sys
root = pathlib.Path(os.environ['VIDBEE_TEST_CONTAINER'])
if sys.argv[1] == 'inspect':
 print(json.dumps([{'State': {'Running': os.environ.get('VIDBEE_TEST_RUNNING') == '1'}, 'Config': {'Image': 'legacy-fixture', 'Labels': {'com.docker.compose.project': 'denny-vidbee', 'com.docker.compose.service': 'api'}}}]))
elif sys.argv[1] == 'cp':
 source = root / sys.argv[2].split(':', 1)[1].lstrip('/')
 if not source.exists():
  print('Could not find the file', file=sys.stderr); sys.exit(1)
 shutil.copytree(source, sys.argv[3], dirs_exist_ok=True, symlinks=True)
else:
 raise SystemExit('Unexpected Docker operation')
""")
        docker.chmod(0o755)
        self.env = {**os.environ, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"], "VIDBEE_TEST_CONTAINER": str(self.fixture)}
        self.output = self.root / "snapshot"
        self.target = self.root / "app-data"
        self.cmd = [sys.executable, str(APP / "tools/capture-legacy-data.py"), "--output", str(self.output), "--stage-settings-to", str(self.target)]

    def tearDown(self):
        self.temp.cleanup()

    def run_capture(self, expected=0, **env):
        result = subprocess.run(self.cmd, env={**self.env, **env}, text=True, capture_output=True)
        if expected == 0:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def test_captures_state_and_rewrites_only_settings_paths(self):
        self.run_capture()
        original = json.loads((self.output / "legacy-settings/web-settings.json").read_text())
        restored = json.loads((self.target / "web-settings.json").read_text())
        self.assertEqual(original["cookiesPath"], "/app/apps/api/.data/settings-files/cookies.txt")
        self.assertEqual(restored["cookiesPath"], "/app/.data/settings-files/cookies.txt")
        self.assertEqual(restored["theme"], "dark")
        self.assertEqual((self.target / "settings-files/cookies.txt").read_text(), "private-test-cookie\n")
        self.assertEqual((self.output / "app-data/fixture.db").read_bytes(), b"opaque-test-database")
        self.assertEqual((self.output / "queue-data/fixture.db").read_bytes(), b"opaque-test-database")
        self.assertEqual((self.output / "legacy-settings/web-settings.json").stat().st_mode & 0o777, 0o600)

    def test_repeated_capture_and_staging_are_idempotent(self):
        self.run_capture()
        before = (self.output / "snapshot.json").read_bytes()
        self.run_capture()
        self.assertEqual((self.output / "snapshot.json").read_bytes(), before)

    def test_running_container_is_rejected(self):
        self.run_capture(expected=1, VIDBEE_TEST_RUNNING="1")
        self.assertFalse(self.output.exists())

    def test_existing_settings_are_not_overwritten(self):
        self.target.mkdir()
        (self.target / "web-settings.json").write_text("unrelated existing settings")
        self.run_capture(expected=1)
        self.assertEqual((self.target / "web-settings.json").read_text(), "unrelated existing settings")
        self.assertFalse((self.target / "settings-files").exists())

    def test_tampered_snapshot_is_rejected(self):
        self.run_capture()
        (self.output / "queue-data/fixture.db").write_bytes(b"modified")
        self.run_capture(expected=1)

    def test_symlink_in_container_state_is_rejected(self):
        (self.settings / "escape").symlink_to(self.root / "elsewhere")
        self.run_capture(expected=1)
        self.assertFalse(self.output.exists())

    def test_two_different_settings_locations_require_manual_resolution(self):
        production = self.fixture / "app/.data"
        production.mkdir()
        (production / "web-settings.json").write_text('{}')
        self.run_capture(expected=1)
        self.assertFalse(self.output.exists())

    def test_symlink_settings_destination_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        self.target.symlink_to(outside, target_is_directory=True)
        self.run_capture(expected=1)
        self.assertEqual(list(outside.iterdir()), [])

    def test_symlink_snapshot_destination_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        self.output.symlink_to(outside, target_is_directory=True)
        self.run_capture(expected=1)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
