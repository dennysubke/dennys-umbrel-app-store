#!/usr/bin/env python3
"""Package regression checks; this does not execute Overleaf or migrate data."""

from pathlib import Path
from copy import deepcopy
import importlib.util
import io
import unittest
from unittest.mock import patch
import urllib.request
import yaml
from replica_config import assert_same_replica

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "denny-overleaf"
COMPOSE = yaml.safe_load((APP / "docker-compose.yml").read_text())
MANIFEST = yaml.safe_load((APP / "umbrel-app.yml").read_text())
SERVICES = COMPOSE["services"]


class RegistryRedirect(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("overleaf_registry", Path(__file__).with_name("verify-images.py"))
        self.registry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.registry)

    def test_authentication_stays_on_the_registry_request(self):
        registry = self.registry
        content = b'{"architecture":"amd64"}'
        for status in (302, 307):
            for name in ("Authorization", "authorization"):
                with self.subTest(status=status, name=name):
                    def open_request(request, timeout):
                        self.assertEqual(request.get_header("Authorization"), "Bearer fixture-token")
                        self.assertEqual(timeout, 30)
                        redirected = urllib.request.HTTPRedirectHandler().redirect_request(
                            request, None, status, "Redirect", {},
                            "https://cdn.example.test/blob?signature=fixture",
                        )
                        self.assertFalse(redirected.has_header("Authorization"))
                        self.assertEqual(redirected.get_header("Accept"), registry.ACCEPT)
                        response = io.BytesIO(content)
                        response.headers = {"Content-Type": "application/json"}
                        return response

                    with patch.object(urllib.request, "urlopen", side_effect=open_request) as transport:
                        data, headers = registry.get(
                            "https://registry.example.test/v2/app/blobs/fixture",
                            {name: "Bearer fixture-token", "Accept": registry.ACCEPT},
                        )
                    transport.assert_called_once()
                    self.assertEqual(data, content)
                    self.assertEqual(headers["Content-Type"], "application/json")

    def test_http_diagnostics_do_not_reveal_signed_urls_or_error_bodies(self):
        for body, suffix in (
            (b"<Error><Code>InvalidArgument</Code><Message>secret body</Message></Error>", " (storage code InvalidArgument)"),
            (b"secret body", ""),
        ):
            with self.subTest(body=body):
                error = urllib.error.HTTPError(
                    "https://cdn.example.test/blob?signature=secret-signature", 400,
                    "Bad Request", {}, io.BytesIO(body),
                )
                with patch.object(urllib.request, "urlopen", side_effect=error):
                    with self.assertRaises(RuntimeError) as caught:
                        self.registry.get("https://registry.example.test/blob")
                self.assertEqual(str(caught.exception), "Registry download failed: HTTP 400 from cdn.example.test" + suffix)


class ReplicaConfigComparison(unittest.TestCase):
    def setUp(self):
        self.before = {
            "_id": "overleaf", "version": 1, "term": 1, "protocolVersion": 1,
            "members": [{"_id": 0, "host": "mongo:27017", "votes": 1}],
            "settings": {"replicaSetId": {"$oid": "6b132fa7df7b881ad079c730"}},
        }

    def test_repeat_initialization_preserves_every_field(self):
        assert_same_replica(self.before, deepcopy(self.before))

    def test_restart_accepts_the_observed_new_election_term(self):
        after = deepcopy(self.before)
        after["term"] = 2
        assert_same_replica(self.before, after, restarted=True)

    def test_repeat_initialization_rejects_an_election_change(self):
        after = deepcopy(self.before)
        after["term"] = 2
        with self.assertRaisesRegex(AssertionError, "unexpectedly changed"):
            assert_same_replica(self.before, after)

    def test_restart_rejects_missing_or_backwards_elections(self):
        for term in (0, 1):
            with self.subTest(term=term):
                after = deepcopy(self.before)
                after["term"] = term
                with self.assertRaisesRegex(AssertionError, "did not advance"):
                    assert_same_replica(self.before, after, restarted=True)

    def test_restart_rejects_configuration_or_identity_changes(self):
        changes = {
            "_id": "replacement", "version": 2,
            "members": [{"_id": 0, "host": "other:27017", "votes": 1}],
            "settings": {"replicaSetId": {"$oid": "6b132fa7df7b881ad079c731"}},
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                after = deepcopy(self.before)
                after.update({"term": 2, field: value})
                with self.assertRaisesRegex(AssertionError, "identity/configuration changed"):
                    assert_same_replica(self.before, after, restarted=True)

    def test_restart_rejects_dropped_config_fields(self):
        after = deepcopy(self.before)
        after["term"] = 2
        del after["protocolVersion"]
        with self.assertRaisesRegex(AssertionError, "identity/configuration changed"):
            assert_same_replica(self.before, after, restarted=True)

    def test_restart_rejects_missing_or_invalid_terms(self):
        for term in (None, "2", True):
            with self.subTest(term=term):
                after = deepcopy(self.before)
                after["term"] = term
                with self.assertRaisesRegex(AssertionError, "Missing/invalid election term"):
                    assert_same_replica(self.before, after, restarted=True)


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
