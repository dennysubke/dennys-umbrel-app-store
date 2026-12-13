#!/usr/bin/env python3
"""Prove that a clean 4.5.0 checkout contains every official packaged asset."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

source, official, report = map(Path, sys.argv[1:])
expected = {
    "Hypersomnia.js": "44bc0c5773672ab5f03428a33bc3fd817c300dbe007285330e225f547b514543",
    "Hypersomnia.data": "a6cc0dc790d0c9aede639a86a4c225e334215ea170386a7c92f3ff6ceb7bf91b",
}
for name, digest in expected.items():
    assert hashlib.sha256((official / name).read_bytes()).hexdigest() == digest, name
javascript = (official / "Hypersomnia.js").read_text()
start = javascript.index("loadPackage({") + len("loadPackage(")
# The upstream minifier removes quotes from object keys. Parse only the data
# literal; never evaluate downloaded JavaScript as code.
literal = re.sub(r"([,{])([A-Za-z_$][A-Za-z0-9_$]*):", r'\1"\2":', javascript[start:])
metadata, _ = json.JSONDecoder().raw_decode(literal)
data = (official / "Hypersomnia.data").read_bytes()
assert len(data) == metadata["remote_package_size"]
assert len(metadata["files"]) == 2430
tracked = {}
for line in subprocess.check_output(
    ["git", "-C", str(source), "ls-tree", "-r", "HEAD", "hypersomnia"], text=True
).splitlines():
    fields, name = line.split("\t", 1)
    tracked[name] = fields.split()[2]

neon_maps = []
differences = []
seen = set()
for entry in metadata["files"]:
    name = entry["filename"]
    relative = PurePosixPath(name)
    assert relative.is_absolute() and ".." not in relative.parts and name not in seen, name
    seen.add(name)
    assert 0 <= entry["start"] < entry["end"] <= len(data), name
    upstream = "hypersomnia" + name
    assert upstream in tracked, f"Official asset is missing from source: {name}"
    blob = data[entry["start"]:entry["end"]]
    digest = hashlib.sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest()
    if digest != tracked[upstream]:
        differences.append(name)
    if name.endswith(".neon_map.png"):
        assert digest == tracked[upstream], name
        neon_maps.append(name)

# The tag contains the authoritative full upstream license. All actual game
# resources, configuration and changelog must match the reviewed release bytes.
assert differences == ["/detail/hrtf/LICENSE-SADIE-II.txt"], differences
assert len(neon_maps) == 7, neon_maps
assert '#define SODIUM_VERSION_STRING "1.0.22"' in (
    source / "src/3rdparty/libsodium/include/sodium/version.h"
).read_text()
result = {
    "verified_official_files": expected,
    "packaged_asset_count": len(seen),
    "missing_source_assets": [],
    "tracked_neon_maps": neon_maps,
    "license_text_difference": differences,
    "generated_cache_seed_required": False,
}
report.write_text(json.dumps(result, indent=2) + "\n")
print("Verified 2,430 tracked assets, including all seven neon maps; no cache seed is missing.")
