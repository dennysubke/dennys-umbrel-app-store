"""Export the upstream Poetry lock, including distribution hashes, for pip."""
import tomllib
from pathlib import Path

lock = tomllib.loads(Path("poetry.lock").read_text())
for package in lock["package"]:
    if "main" not in package["groups"]:
        continue
    marker = package.get("markers", "")
    if isinstance(marker, dict):
        marker = marker.get("main", "")
    condition = f"; {marker}" if marker else ""
    hashes = " ".join("--hash=" + file["hash"] for file in package["files"])
    print(f"{package['name']}=={package['version']}{condition} {hashes}")
