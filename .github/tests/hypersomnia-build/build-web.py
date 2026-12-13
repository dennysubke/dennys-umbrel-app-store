#!/usr/bin/env python3
"""Mirror only the reviewed official 4.5.0 browser files; changed bytes fail closed."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

version = os.environ["HYPERSOMNIA_VERSION"]
upstream_commit = os.environ["HYPERSOMNIA_UPSTREAM_COMMIT"]
assert version == "4.5.0"
assert upstream_commit == "6388105856a7d93d1b322f137c3a8a65bea76277"
checksums = Path(__file__).with_name("web-SHA256SUMS").read_text().splitlines()
output = Path("release-assets")
output.mkdir(exist_ok=True)
epoch = subprocess.check_output(["git", "show", "-s", "--format=%ct", "HEAD"], text=True).strip()

with tempfile.TemporaryDirectory(prefix="hypersomnia-web-") as temporary:
    root = Path(temporary)
    for line in checksums:
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_./-]+)", line)
        if not match:
            raise SystemExit("Invalid checksum manifest line")
        digest, relative = match.groups()
        if relative.startswith("/") or ".." in Path(relative).parts:
            raise SystemExit("Invalid artifact path")
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            "curl", "--fail", "--location", "--proto", "=https", "--tlsv1.2",
            "--retry", "3", "--connect-timeout", "30", "--max-time", "600",
            "--output", str(target), "https://play.hypersomnia.io/" + relative,
        ], check=True)
        with target.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            raise SystemExit(f"Upstream {relative} changed; review a new version instead of publishing these bytes")
        print(f"Verified {relative}: {digest}", flush=True)

    wasm = (root / "Hypersomnia.wasm").read_bytes()
    if not wasm.startswith(b"\0asm\x01\0\0\0") or upstream_commit.encode() not in wasm:
        raise SystemExit("Browser build does not match the reviewed WebAssembly/source revision")
    archive = output / f"hypersomnia-web-{version}.tar.gz"
    subprocess.run([
        "tar", "--sort=name", f"--mtime=@{epoch}", "--owner=0", "--group=0",
        "--numeric-owner", "-czf", str(archive.resolve()), "-C", str(root), ".",
    ], check=True)
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    archive.with_name(archive.name + ".sha256").write_text(f"{checksum}  {archive.name}\n")
