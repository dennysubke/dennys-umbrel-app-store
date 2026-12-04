"""Package regressions for Gladys; this does not claim a runtime migration pass."""
import re
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "denny-gladys"
COMPOSE = yaml.safe_load((APP / "docker-compose.yml").read_text())
MANIFEST = yaml.safe_load((APP / "umbrel-app.yml").read_text())


class GladysPackageTests(unittest.TestCase):
    def test_release_is_pinned_and_matches_manifest(self):
        reference = COMPOSE["services"]["gladys"]["image"]
        match = re.fullmatch(r"gladysassistant/gladys:v(\d+\.\d+\.\d+)@sha256:[0-9a-f]{64}", reference)
        self.assertIsNotNone(match, "Use an immutable official release image")
        self.assertEqual(MANIFEST["version"], match[1])

    def test_store_cannot_start_a_second_global_updater(self):
        for service in COMPOSE["services"].values():
            self.assertNotIn("watchtower", service.get("image", "").lower())

    def test_existing_database_is_not_replaced_by_an_empty_mount(self):
        gladys = COMPOSE["services"]["gladys"]
        target = "/var/lib/gladysassistant"
        mounts = [volume.split(":") for volume in gladys["volumes"]]
        database_mounts = [volume for volume in mounts if volume[1] == target]
        self.assertEqual(database_mounts, [[target, target]],
                         "Changing the legacy mount requires a separately tested storage migration")
        self.assertEqual(gladys["environment"]["SQLITE_FILE_PATH"], target + "/gladys-production.db")

    def test_network_discovery_and_store_port_remain_aligned(self):
        gladys = COMPOSE["services"]["gladys"]
        self.assertEqual(gladys["network_mode"], "host")
        self.assertEqual(gladys["cgroup"], "host")
        self.assertTrue(gladys["privileged"])
        self.assertEqual(MANIFEST["port"], 9212)
        self.assertEqual(gladys["environment"]["SERVER_PORT"], MANIFEST["port"])

    def test_upgrade_notes_explain_external_storage_and_restore(self):
        notes = MANIFEST["releaseNotes"]
        self.assertIn("/var/lib/gladysassistant", notes)
        self.assertIn("DuckDB", notes)
        self.assertIn("restore", notes.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
