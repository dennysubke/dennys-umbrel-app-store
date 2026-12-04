#!/usr/bin/env python3
"""Package regression checks; this does not execute Overleaf or migrate data."""

from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "denny-overleaf"
COMPOSE = yaml.safe_load((APP / "docker-compose.yml").read_text())
MANIFEST = yaml.safe_load((APP / "umbrel-app.yml").read_text())
SERVICES = COMPOSE["services"]


class OverleafPackage(unittest.TestCase):
    def test_patch_image_and_manifest_agree(self):
        self.assertEqual(MANIFEST["version"], "4.2.9")
        self.assertEqual(
            SERVICES["web"]["image"],
            "sharelatex/sharelatex:4.2.9@sha256:d6f75a80484ecb44cfcc7b38c34d0259d8cc49eed9f767b6caf8588e7a53fc1a",
        )

    def test_database_image_is_identical_in_server_and_initializer(self):
        self.assertEqual(SERVICES["mongo"]["image"], SERVICES["mongo-init-replica"]["image"])
        self.assertEqual(
            SERVICES["mongo"]["image"],
            "mongo:4.4@sha256:52c42cbab240b3c5b1748582cc13ef46d521ddacae002bbbda645cebed270ec0",
        )
        self.assertEqual(
            SERVICES["redis"]["image"],
            "redis:6.2@sha256:5610a8ffeaf386ecc7b6c8f070662a7a9d01bc7eafe237152a7d16e05b84afc9",
        )

    def test_all_existing_persistent_paths_are_preserved(self):
        for service, path in {
            "web": "${APP_DATA_DIR}/data/sharelatex:/var/lib/sharelatex",
            "mongo": "${APP_DATA_DIR}/data/mongo:/data/db",
            "redis": "${APP_DATA_DIR}/data/redis:/data",
        }.items():
            with self.subTest(service=service):
                self.assertIn(path, SERVICES[service]["volumes"])

    def test_web_waits_for_successful_replica_readiness(self):
        self.assertEqual(
            SERVICES["web"]["depends_on"]["mongo-init-replica"]["condition"],
            "service_completed_successfully",
        )
        initializer = SERVICES["mongo-init-replica"]
        self.assertEqual(initializer["depends_on"]["mongo"]["condition"], "service_healthy")
        self.assertIn("${APP_DATA_DIR}/hooks/init-replica.js:/opt/overleaf/init-replica.js:ro", initializer["volumes"])
        self.assertEqual(initializer["entrypoint"], ["mongo", "--host", "mongo", "--quiet", "/opt/overleaf/init-replica.js"])
        self.assertTrue((APP / "hooks/init-replica.js").is_file())

    def test_image_platform_and_healthcheck_exit_status(self):
        self.assertEqual(SERVICES["web"]["platform"], "linux/amd64")
        health = SERVICES["mongo"]["healthcheck"]["test"]
        self.assertEqual(health[0], "CMD")
        self.assertIn("quit(db.adminCommand({ping: 1}).ok === 1 ? 0 : 1)", health)

    def test_umbrel_proxy_and_data_service_isolation_are_preserved(self):
        self.assertEqual(MANIFEST["port"], 8063)
        self.assertEqual(SERVICES["app_proxy"]["environment"]["APP_HOST"], "denny-overleaf_web_1")
        self.assertEqual(SERVICES["app_proxy"]["environment"]["APP_PORT"], 80)
        for service in ("mongo", "redis"):
            self.assertNotIn("ports", SERVICES[service])


if __name__ == "__main__":
    unittest.main(verbosity=2)
