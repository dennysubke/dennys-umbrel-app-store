#!/usr/bin/env bash
set -euo pipefail

# Umbrel's LAN ingress handles incoming packets; a browser on the server itself
# uses a separate loopback listener. Give the test client its own LAN interface.
if [[ $1 == setup ]]; then
  sudo ip netns add cryptpad-lan
  sudo ip link add cp-gateway type veth peer name cp-client
  sudo ip link set cp-client netns cryptpad-lan
  sudo ip addr add 198.18.237.1/30 dev cp-gateway
  sudo ip link set cp-gateway up
  sudo ip -n cryptpad-lan link set lo up
  sudo ip -n cryptpad-lan addr add 198.18.237.2/30 dev cp-client
  sudo ip -n cryptpad-lan link set cp-client up
  exit 0
fi

if [[ $1 == create ]]; then
  app_ip=$(python3 - "$RUNNER_TEMP/cryptpad-config.js" <<'PY'
import ipaddress, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit
config = json.loads(re.search(r'return (\{.*\});', Path(sys.argv[1]).read_text(), re.S)[1])
print(ipaddress.IPv4Address(urlsplit(config['httpSafeOrigin']).hostname))
PY
  )
  sudo ip -n cryptpad-lan route add "$app_ip/32" via 198.18.237.1
fi

sudo ip netns exec cryptpad-lan sudo -H -u "$(id -un)" env RUNNER_TEMP="$RUNNER_TEMP" PATH="$PATH" \
  python3 .github/tests/cryptpad/browser.py "$1"
