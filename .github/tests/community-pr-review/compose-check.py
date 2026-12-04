#!/usr/bin/env python3
"""Render packages with Docker Compose and the official umbrelOS 2.0 gateway.

This checks Compose syntax/interpolation/dependencies, without a Docker daemon.
Set COMPOSE_BIN to a standalone Compose binary, otherwise `docker compose` is used.
The upstream fragment is downloaded read-only and pinned to the OS release commit.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.request import urlopen

import yaml

ROOT = Path(__file__).resolve().parents[3]
SOURCE = "9298257b0e904ca8d8270b1702672666343f0b86"
FRAGMENT_URL = (
    "https://raw.githubusercontent.com/getumbrel/umbrel/" + SOURCE
    + "/packages/umbreld/source/modules/apps/legacy-compat/docker-compose.app_gateway.yml"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--fragment", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    fragment = args.fragment.read_bytes() if args.fragment else urlopen(FRAGMENT_URL, timeout=30).read()
    parsed_fragment = yaml.safe_load(fragment)
    assert parsed_fragment == {"services": {"app_proxy": {"image": "app-proxy-config-only"}}}
    command = [os.environ["COMPOSE_BIN"]] if os.environ.get("COMPOSE_BIN") else ["docker", "compose"]
    output = {"umbrelSource": SOURCE, "scope": "compose config only", "packages": {}}
    with tempfile.TemporaryDirectory(prefix="community-compose-") as temporary:
        gateway = Path(temporary) / "gateway.yml"
        gateway.write_bytes(fragment)
        for app in ("denny-gladys", "denny-overleaf", "denny-vidbee"):
            compose_path = args.root / app / "docker-compose.yml"
            original = yaml.safe_load(compose_path.read_text())
            flags = ["--project-name", app]
            if "app_proxy" in original["services"]:
                flags += ["--file", str(gateway)]
            flags += ["--file", str(compose_path)]
            environment = {
                **os.environ,
                "APP_DATA_DIR": f"/home/umbrel/umbrel/app-data/{app}",
                "APP_ID": app,
                "UMBREL_ROOT": "/home/umbrel/umbrel",
                "DEVICE_DOMAIN_NAME": "umbrel.local",
            }
            result = subprocess.run(command + flags + ["config", "--format", "json"],
                                    env=environment, text=True, capture_output=True, check=True)
            rendered = json.loads(result.stdout)
            assert set(rendered["services"]) == set(original["services"])
            output["packages"][app] = rendered
            print(f"PASS: {app}: real Compose parsing and environment interpolation")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
