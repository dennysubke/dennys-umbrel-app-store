"""Check the package seen by Compose and, on CI, the actual access of every declared mount."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

import yaml


ROOT = Path(__file__).resolve().parents[3]
# Home source, target in app. None denotes a folder selected through umbrelOS settings.
APPS = {
    "bitplay": ("web", [("Downloads/BitPlay", "/app/torrent-data")]),
    "blackcandy": ("server", [("Music", "/media_data/Umbrel-Music"), ("Downloads", "/media_data/Umbrel-Downloads")]),
    "swingmusic": ("server", [("Music", "/shared/music"), ("Downloads", "/downloads")]),
    "booklore": ("web", [("Books", "/shared/books"), ("Downloads", "/downloads")]),
    "kavita": ("web", [("Books", "/shared/books"), ("Downloads", "/downloads")]),
    "emby": ("server", [("Videos", "/shared/videos"), ("Music", "/shared/music"), ("Downloads", "/downloads")]),
    "stremio": ("server", [(None, "/root/Videos"), (None, "/root/Downloads")]),
    "decypharr": ("web", [("Downloads/Decypharr", "/downloads")]),
    "papra": ("web", [("Documents/Papra", "/app/ingestion")]),
    "readur": ("app", [("Documents/Readur", "/shared/documents"), (None, "/downloads")]),
}
WRITABLE = {("bitplay", "/app/torrent-data"), ("decypharr", "/downloads"),
            ("papra", "/app/ingestion"), ("kavita", "/downloads")}


def check_mounts(label, mounts):
    args = ["docker", "run", "--rm", "--network", "none"]
    # /root is only traversable by the Stremio image's own default user.
    if label != "stremio":
        args += ["--user", "1000:1000"]
    for source, target, read_only in mounts:
        args += ["--volume", f"{source}:{target}:{'ro' if read_only else 'rw'}"]
    script = """
        set -eu
        while [ "$#" -gt 0 ]; do
          test "$(cat "$1/fixture")" = "$2"
          if touch "$1/.write-test" 2>/dev/null; then
            test "$3" = rw
            rm "$1/.write-test"
          else
            test "$3" = ro
          fi
          shift 3
        done
    """
    args += ["busybox:1.37.0", "sh", "-c", script, "check"]
    for source, target, read_only in mounts:
        args += [target, str(source), "ro" if read_only else "rw"]
    subprocess.run(args, check=True)


def verify(work, test_io):
    proxy = work / "proxy.json"
    proxy.write_text(json.dumps({"services": {"app_proxy": {"image": "busybox:1.37.0"}}}))
    for app, (service, expected) in APPS.items():
        package = ROOT / f"denny-{app}"
        appdata = work / "app-data" / package.name
        env = dict(os.environ, UMBREL_ROOT=str(work), APP_DATA_DIR=str(appdata), DEVICE_DOMAIN_NAME="umbrel.local")
        compose = shlex.split(os.environ.get("COMPOSE_BIN", "docker compose"))
        rendered = subprocess.check_output(compose + ["-f", str(proxy), "-f", str(package / "docker-compose.yml"),
                                                     "config", "--format", "json"], env=env)
        services = json.loads(rendered)["services"]
        manifest = yaml.safe_load((package / "umbrel-app.yml").read_text())
        slots = manifest["folderAccess"]
        assert len({slot["id"] for slot in slots}) == len(slots)
        declared = {m["targetPath"]: m for slot in slots for m in slot["mounts"]}
        assert set(declared) == {target for _, target in expected}
        volumes = {v["target"]: v for v in services[service]["volumes"]}
        mounts = []
        for relative, target in expected:
            read_only = (app, target) not in WRITABLE
            assert declared[target]["service"] == service and declared[target]["readOnly"] == read_only
            if relative:
                # The Umbrel runtime rewrites this one legacy source, including on upgrade.
                source = volumes[target]["source"].replace("/data/storage/downloads", "/home/Downloads")
                folder = work / "home" / relative
                assert source == str(folder) and bool(volumes[target].get("read_only")) == read_only
            else:
                assert target not in volumes
                folder = work / "home" / "Selected" / Path(target).name
            if test_io:
                folder.mkdir(parents=True, exist_ok=True)
                os.chown(folder, 1000, 1000)
                (folder / "fixture").write_text(str(folder))
                mounts.append((folder, target, read_only))
        for name, config in services.items():
            if name != service:
                assert all(not v.get("source", "").startswith(str(work / "home")) for v in config.get("volumes", []))
        if test_io:
            check_mounts(app, mounts)
        print(f"{app}: {len(expected)} folder(s) verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mount-io", action="store_true", help="run real Docker read/write checks as root")
    with tempfile.TemporaryDirectory() as work:
        verify(Path(work), parser.parse_args().mount_io)
