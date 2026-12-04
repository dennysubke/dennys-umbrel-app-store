#!/usr/bin/env python3
"""Verify pinned Docker Hub manifests/configs without pulling container layers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import yaml

ROOT = Path(__file__).resolve().parents[3]
BASELINE = "sharelatex/sharelatex:4.2.8@sha256:904776b0e0722ba4f44e5397cba33bfe9584488c74c0aa7accce96a2477b2761"
ACCEPT = ", ".join((
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
))


def get(url, headers=None):
    request = urllib.request.Request(url)
    for key, value in (headers or {}).items():
        # Registry tokens must not accompany the CDN's signed redirect URL.
        add_header = request.add_unredirected_header if key.lower() == "authorization" else request.add_header
        add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read(), dict(response.headers)
    except urllib.error.HTTPError as error:
        storage_code = None
        try:
            storage_code = ET.fromstring(error.read(65536)).findtext("Code")
        except ET.ParseError:
            pass
        detail = f"HTTP {error.code} from {urllib.parse.urlsplit(error.url).hostname}"
        if storage_code and len(storage_code) <= 64 and storage_code.isascii() and storage_code.isalnum():
            detail += f" (storage code {storage_code})"
        # Do not log bearer tokens, signed redirect URLs or response bodies.
        raise RuntimeError("Registry download failed: " + detail) from None


def verify(image):
    tagged, digest = image.split("@", 1)
    repository, tag = tagged.rsplit(":", 1)
    if "/" not in repository:
        repository = "library/" + repository
    token_data, _ = get("https://auth.docker.io/token?service=registry.docker.io&scope=repository:" + repository + ":pull")
    token = json.loads(token_data)["token"]
    headers = {"Authorization": "Bearer " + token, "Accept": ACCEPT}
    base = "https://registry-1.docker.io/v2/" + repository
    raw, response_headers = get(base + "/manifests/" + digest, headers)
    calculated = "sha256:" + hashlib.sha256(raw).hexdigest()
    assert calculated == digest, f"Manifest SHA-256 mismatch for {image}"
    digest_header = next((v for k, v in response_headers.items() if k.lower() == "docker-content-digest"), None)
    assert digest_header == digest, f"Registry digest header mismatch for {image}"
    manifest = json.loads(raw)
    config = None
    if "manifests" in manifest:
        platforms = [item.get("platform", {}) for item in manifest["manifests"]]
    else:
        config_digest = manifest["config"]["digest"]
        raw_config, _ = get(base + "/blobs/" + config_digest, headers)
        assert "sha256:" + hashlib.sha256(raw_config).hexdigest() == config_digest
        config = json.loads(raw_config)
        platforms = [{"os": config["os"], "architecture": config["architecture"]}]
    native = sorted({p["architecture"] for p in platforms if p.get("os") == "linux"})
    return {"image": image, "digest_verified": True, "native_linux_architectures": native,
            "manifest": manifest, "config": config}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional JSON evidence file")
    args = parser.parse_args()
    compose = yaml.safe_load((ROOT / "denny-overleaf/docker-compose.yml").read_text())
    services = compose["services"]
    assert services["mongo"]["image"] == services["mongo-init-replica"]["image"]
    images = [BASELINE, services["web"]["image"], services["mongo"]["image"], services["redis"]["image"]]
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(verify, images))
    for result in results[:2]:
        assert "amd64" in result["native_linux_architectures"]
    for result in results[2:]:
        assert {"amd64", "arm64"}.issubset(result["native_linux_architectures"])
    before, after = results[:2]
    comparison = {
        "baseline_and_candidate_layers_identical": before["manifest"].get("layers") == after["manifest"].get("layers"),
        "baseline_layer_count": len(before["manifest"].get("layers", [])),
        "candidate_layer_count": len(after["manifest"].get("layers", [])),
        "baseline_and_candidate_rootfs_identical": bool(before["config"] and after["config"] and before["config"].get("rootfs") == after["config"].get("rootfs")),
    }
    evidence = {"images": results, "comparison": comparison}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps({"images": [{k: v for k, v in result.items() if k not in ("manifest", "config")} for result in results],
                      "comparison": comparison}, indent=2))


if __name__ == "__main__":
    main()
