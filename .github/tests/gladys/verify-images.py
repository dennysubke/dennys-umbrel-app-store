"""Check real registry bytes and native amd64/arm64 configs, without pulling layers."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import yaml


ROOT = Path(__file__).resolve().parents[3]
compose = yaml.safe_load((ROOT / "denny-gladys/docker-compose.yml").read_text())
reference = compose["services"]["gladys"]["image"]
image, digest = reference.split("@")
repository, tag = image.rsplit(":", 1)
assert repository == "gladysassistant/gladys"
accept = ",".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])


def get(url, headers=None, expected_digest=None):
    request = Request(url, headers={"User-Agent": "Gladys-Umbrel-review"})
    for key, value in (headers or {}).items():
        # Registry tokens must not accompany the CDN's signed redirect URL.
        add_header = request.add_unredirected_header if key.lower() == "authorization" else request.add_header
        add_header(key, value)
    with urlopen(request, timeout=30) as response:
        raw = response.read()
        actual = "sha256:" + hashlib.sha256(raw).hexdigest()
        if expected_digest is not None:
            assert actual == expected_digest, (url, actual, expected_digest)
        declared = response.headers.get("Docker-Content-Digest")
        if declared:
            assert declared == actual, (url, "incorrect registry header digest")
        return json.loads(raw)


token = get("https://auth.docker.io/token?" + urlencode({
    "service": "registry.docker.io", "scope": "repository:" + repository + ":pull",
}))["token"]
headers = {"Authorization": "Bearer " + token, "Accept": accept}
registry = "https://registry-1.docker.io/v2/" + repository
index = get(registry + "/manifests/" + tag, headers, digest)
assert get(registry + "/manifests/" + digest, headers, digest) == index
evidence = {"image": reference, "platforms": {}}
for architecture in ("amd64", "arm64"):
    candidates = [entry for entry in index["manifests"]
                  if entry.get("platform", {}).get("os") == "linux"
                  and entry["platform"].get("architecture") == architecture]
    assert len(candidates) == 1, (architecture, "expected one native image")
    entry = candidates[0]
    manifest = get(registry + "/manifests/" + entry["digest"], headers, entry["digest"])
    config_digest = manifest["config"]["digest"]
    config = get(registry + "/blobs/" + config_digest, headers, config_digest)
    assert (config["os"], config["architecture"]) == ("linux", architecture)
    evidence["platforms"]["linux/" + architecture] = {
        "manifest": entry["digest"], "config": config_digest,
        "labels": config.get("config", {}).get("Labels", {}),
    }
print(json.dumps(evidence, indent=2))
