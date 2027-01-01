#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
docker run --rm --network none --user 65532:65532 --cap-drop ALL --security-opt no-new-privileges -v "$PWD/start.py.template:/run/start.py:ro" --entrypoint python3 ghcr.io/berriai/litellm:v1.116.0@sha256:3da50b8ad7c69c7188b1da1bde3c42f0b60d87abdf4d931a374e916dfc041c31 -c 'import runpy,pathlib; f=runpy.run_path("/run/start.py")["adapt"]; root=pathlib.Path("/var/lib/litellm/ui"); f(root);f(root);print("Discovery verified")'
