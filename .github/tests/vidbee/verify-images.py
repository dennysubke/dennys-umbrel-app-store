#!/usr/bin/env python3
"""Verify live GHCR indexes/configs for the exact VidBee Compose image pins."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.request

import yaml

REVISION = "14dcdaea9b75239f0f7cf0bd2cc22c1a06493bb2"
ACCEPT = ", ".join((
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
))


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def verify_image(image):
    match = re.fullmatch(r"ghcr\.io/(nexmoe/vidbee-(?:api|web)):([^@]+)@(sha256:[0-9a-f]{64})", image)
    if not match:
        raise RuntimeError(f"Not an expected pinned VidBee image: {image}")
    repo, tag, expected_digest = match.groups()
    with urllib.request.urlopen(f"https://ghcr.io/token?scope=repository:{repo}:pull", timeout=30) as response:
        token = json.load(response)["token"]

    def get(kind, reference):
        request = urllib.request.Request(f"https://ghcr.io/v2/{repo}/{kind}/{reference}", headers={"Accept": ACCEPT})
        # Registry tokens must not accompany the CDN's signed redirect URL.
        request.add_unredirected_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
            header_digest = response.headers.get("Docker-Content-Digest")
        actual = sha256(data)
        if reference.startswith("sha256:") and actual != reference:
            raise RuntimeError(f"Content digest mismatch for {repo} {reference}")
        if header_digest and actual != header_digest:
            raise RuntimeError(f"Registry digest header mismatch for {repo} {reference}")
        return json.loads(data), actual

    index, actual_digest = get("manifests", tag)
    if actual_digest != expected_digest:
        raise RuntimeError(f"Compose digest and current tag differ for {repo}:{tag}")
    platforms = {}
    for descriptor in index.get("manifests", []):
        platform = descriptor.get("platform", {})
        if platform.get("os") != "linux" or platform.get("architecture") not in ("amd64", "arm64"):
            continue
        arch = platform["architecture"]
        manifest, _ = get("manifests", descriptor["digest"])
        config, _ = get("blobs", manifest["config"]["digest"])
        if config.get("os") != "linux" or config.get("architecture") != arch:
            raise RuntimeError(f"Image platform descriptor/config mismatch for {repo} {arch}")
        labels = config.get("config", {}).get("Labels", {})
        if labels.get("org.opencontainers.image.revision") != REVISION:
            raise RuntimeError(f"Unexpected source revision for {repo} {arch}")
        if labels.get("org.opencontainers.image.source") != "https://github.com/nexmoe/VidBee":
            raise RuntimeError(f"Unexpected source repository for {repo} {arch}")
        if config.get("config", {}).get("User") != "node":
            raise RuntimeError(f"Reviewed UID transition changed for {repo} {arch}")
        platforms[arch] = {"manifest_digest": descriptor["digest"], "config_digest": manifest["config"]["digest"], "revision": REVISION, "user": "node"}
    if set(platforms) != {"amd64", "arm64"}:
        raise RuntimeError(f"Missing required architectures for {repo}")
    return {"image": image, "verified_index_digest": actual_digest, "platforms": platforms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compose", type=Path, default=Path(__file__).resolve().parents[3] / "denny-vidbee/docker-compose.yml")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    services = yaml.safe_load(args.compose.read_text())["services"]
    images = sorted({service["image"] for service in services.values() if "image" in service})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(verify_image, images))
    if len(results) != 2:
        raise RuntimeError("Expected exactly the API and web image pins")
    output = {"checked_at": datetime.now(timezone.utc).isoformat(), "source_revision": REVISION, "images": results}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
