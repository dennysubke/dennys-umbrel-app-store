#!/usr/bin/env bash
set -euo pipefail

# The publisher and editor have different origins on one Umbrel. Exercise both
# from a LAN client, so requests to the LAN IP pass through Umbrel's ingress.
if [[ $1 == setup ]]; then
  sudo ip netns add notesnook-lan
  sudo ip link add nn-host type veth peer name nn-client
  sudo ip link set nn-client netns notesnook-lan
  sudo ip addr add 198.18.238.1/30 dev nn-host
  sudo ip link set nn-host up
  sudo ip -n notesnook-lan link set lo up
  sudo ip -n notesnook-lan addr add 198.18.238.2/30 dev nn-client
  sudo ip -n notesnook-lan link set nn-client up
  exit 0
fi

if [[ $1 == write ]]; then
  address=$(docker exec notesnook-host ip -j -4 route get 192.0.2.1 | jq -er '.[0] | .prefsrc // .src')
  hostname=$(docker exec notesnook-host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  sudo ip -n notesnook-lan route add "$address/32" via 198.18.238.1
  sudo mkdir -p /etc/netns/notesnook-lan
  printf '127.0.0.1 localhost\n%s %s\n' "$address" "$hostname" | sudo tee /etc/netns/notesnook-lan/hosts >/dev/null
fi
sudo ip netns exec notesnook-lan sudo -H -u "$(id -un)" env NODE_EXTRA_CA_CERTS="$RUNNER_TEMP/notesnook/ca.crt" RUNNER_TEMP="$RUNNER_TEMP" PATH="$PATH" \
  python3 .github/tests/notesnook/notebook.py "$1"
