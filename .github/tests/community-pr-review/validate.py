#!/usr/bin/env python3
"""Cross-package regressions for community PRs 80-82 (no container runtime)."""

from collections import defaultdict
from pathlib import Path
import re
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
APPS = ("denny-gladys", "denny-overleaf", "denny-vidbee")


class UniqueKeysLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueKeysLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping
)


def read(path):
    return yaml.load(path.read_text(), Loader=UniqueKeysLoader)


class CommunityReview(unittest.TestCase):
    def test_manifests_target_umbrel_2_and_have_valid_identity(self):
        for app in APPS:
            with self.subTest(app=app):
                manifest = read(ROOT / app / "umbrel-app.yml")
                self.assertEqual(manifest["id"], app)
                version = str(manifest["manifestVersion"])
                self.assertRegex(version, r"^\d+(?:\.\d+){0,2}$")
                parts = tuple(map(int, version.split(".")))
                parts += (0,) * (3 - len(parts))
                self.assertLessEqual(parts, (2, 0, 0))
                self.assertIsInstance(manifest["port"], int)
                self.assertTrue(1 <= manifest["port"] <= 65535)
                self.assertIsInstance(manifest["version"], str)
                self.assertTrue(manifest["version"])

    def test_selected_ports_are_unique_across_current_store(self):
        ports = defaultdict(list)
        for path in ROOT.glob("denny-*/umbrel-app.yml"):
            manifest = yaml.safe_load(path.read_text())
            ports[manifest.get("port")].append(path.parent.name)
        for app in APPS:
            with self.subTest(app=app):
                port = read(ROOT / app / "umbrel-app.yml")["port"]
                self.assertEqual(ports[port], [app], f"port {port} is already assigned")

    def test_proxy_targets_survive_umbrel_container_naming(self):
        for app in ("denny-overleaf", "denny-vidbee"):
            with self.subTest(app=app):
                services = read(ROOT / app / "docker-compose.yml")["services"]
                proxy = services["app_proxy"]["environment"]
                target = proxy["APP_HOST"]
                names = {config.get("container_name", f"{app}_{name}_1")
                         for name, config in services.items() if name != "app_proxy"}
                self.assertIn(target, names)
                self.assertTrue(1 <= int(proxy["APP_PORT"]) <= 65535)

    def test_all_runtime_images_are_digest_pinned(self):
        for app in APPS:
            services = read(ROOT / app / "docker-compose.yml")["services"]
            for name, service in services.items():
                if name == "app_proxy":
                    continue  # umbrelOS supplies the gateway; this is metadata only.
                with self.subTest(app=app, service=name):
                    self.assertRegex(service["image"], r"^[^\s]+@sha256:[0-9a-f]{64}$")
                    self.assertNotIn("build", service)

    def test_new_package_bind_files_are_copied_on_umbrel_updates(self):
        # umbrelOS 2.0 app-script copies compose, *.template, exports.sh, torrc,
        # and hooks before startup. A new arbitrary scripts/ file is NOT copied.
        whitelist = {"docker-compose.yml", "exports.sh", "torrc"}
        pattern = re.compile(r"^\$\{APP_DATA_DIR\}/([^:]+)")
        for app in APPS:
            services = read(ROOT / app / "docker-compose.yml")["services"]
            for name, service in services.items():
                for bind in service.get("volumes", []):
                    source = bind.get("source", "") if isinstance(bind, dict) else bind
                    match = pattern.match(source)
                    if not match:
                        continue
                    relative = Path(match.group(1))
                    if relative.parts[0] == "data":
                        continue
                    with self.subTest(app=app, service=name, path=str(relative)):
                        self.assertTrue(
                            relative.parts[0] == "hooks"
                            or relative.name in whitelist
                            or (len(relative.parts) == 1 and relative.suffix == ".template"),
                            "a first upgrade will not receive this package file",
                        )
                        self.assertTrue((ROOT / app / relative).is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
