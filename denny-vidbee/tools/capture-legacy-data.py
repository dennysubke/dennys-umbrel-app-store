#!/usr/bin/env python3
"""Capture a STOPPED legacy API container before Umbrel deletes it during update.

Never stops, removes, starts, or changes a container. The destination is an
immutable, private snapshot; reruns verify it instead of overwriting it.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def docker(*args):
    return subprocess.run(["docker", *args], text=True, capture_output=True, check=False)


def hashes(root):
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise RuntimeError("Snapshot contains an unsupported file or symlink")
        if path.is_file() and path != root / "snapshot.json":
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def copy_container_dir(container, source, destination):
    destination.mkdir()
    result = docker("cp", f"{container}:{source}/.", str(destination))
    if result.returncode:
        # Missing optional state is legitimate; permissions/daemon errors are not.
        if "Could not find the file" in result.stderr or "No such file or directory" in result.stderr:
            destination.rmdir()
            return False
        raise RuntimeError(f"Could not copy {source}; inspect Docker's local error before retrying")
    return True


def capture(container, output):
    if output.exists():
        snapshot = json.loads((output / "snapshot.json").read_text())
        if snapshot.get("format") != 1 or snapshot.get("container") != container:
            raise RuntimeError("Destination is not a matching VidBee snapshot")
        if hashes(output) != snapshot["sha256"]:
            raise RuntimeError("Existing snapshot failed SHA-256 verification")
        return snapshot
    result = docker("inspect", container)
    if result.returncode:
        raise RuntimeError("Cannot inspect the legacy API container")
    info = json.loads(result.stdout)[0]
    labels = info.get("Config", {}).get("Labels", {}) or {}
    if labels.get("com.docker.compose.project") != "denny-vidbee" or labels.get("com.docker.compose.service") != "api":
        raise RuntimeError("Container does not belong to the VidBee API service")
    if info.get("State", {}).get("Running"):
        raise RuntimeError("Stop the API container first; a live SQLite copy is not a consistent backup")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".vidbee-capture-", dir=output.parent) as temp:
        stage = Path(temp)
        copied = {}
        for name, source in {
            "legacy-settings": "/app/apps/api/.data",
            "production-settings": "/app/.data",
            "app-data": "/data/vidbee",
            "queue-data": "/data/downloads/.vidbee",
        }.items():
            copied[name] = copy_container_dir(container, source, stage / name)
        # Validate before reading or copying any container-supplied path.
        hashes(stage)
        settings = [stage / name for name in ("legacy-settings", "production-settings") if copied[name]]
        if len(settings) > 1 and hashes(settings[0]) != hashes(settings[1]):
            raise RuntimeError("Both settings locations contain different data; resolve them manually")
        if settings:
            prepared = stage / "settings-for-upgrade"
            shutil.copytree(settings[0], prepared)
            config = prepared / "web-settings.json"
            if config.exists():
                values = json.loads(config.read_text())
                for key in ("cookiesPath", "configPath"):
                    old = values.get(key)
                    if isinstance(old, str) and old.startswith("/app/apps/api/.data/"):
                        values[key] = "/app/.data/" + old.removeprefix("/app/apps/api/.data/")
                config.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n")
        snapshot = {"format": 1, "container": container, "image": info.get("Config", {}).get("Image"), "copied": copied, "sha256": hashes(stage)}
        (stage / "snapshot.json").write_text(json.dumps(snapshot, indent=2) + "\n")
        # Source cookie files may be world-readable; keep the entire snapshot private.
        for path in stage.rglob("*"):
            path.chmod(0o700 if path.is_dir() else 0o600)
        os.rename(stage, output)
    return snapshot


def stage_settings(output, destination):
    source = output / "settings-for-upgrade"
    if not source.exists():
        return
    entries = hashes(source)
    # Check every collision before writing anything. Existing legacy databases stay put.
    for relative, expected in entries.items():
        target = destination / relative
        if target.is_symlink() or any(parent.is_symlink() for parent in target.parents):
            raise RuntimeError("Refusing a symlink in the settings destination")
        if target.exists() and (not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected):
            raise RuntimeError("Settings destination contains different data; refusing to overwrite it")
    for relative in entries:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with target.open("xb") as stream:
                stream.write((source / relative).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--container", default="denny-vidbee_api_1")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage-settings-to", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    output = args.output.absolute()
    if output.is_symlink():
        raise RuntimeError("Snapshot destination must not be a symlink")
    snapshot = capture(args.container, output)
    if args.stage_settings_to:
        stage_settings(output, args.stage_settings_to.absolute())
    print(f"Verified private snapshot: {len(snapshot['sha256'])} files. No container lifecycle action performed.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, KeyError) as error:
        raise SystemExit(str(error)) from error
