#!/bin/bash
set -e
# Umbrel 2.1 runs its HTTP gateway on the host. Trust only the host
# address on each Docker-managed bridge, never the whole subnet.
TrustedProxies=''
while read -r dev dst via flags rest; do
  [[ $dev == eth* && $dst =~ ^[0-9A-Fa-f]{8}$ && $dst != 00000000 && $via == 00000000 && $flags == 0001 ]] || continue
  printf -v bridge '%d.%d.%d.%d' "0x${dst:6:2}" "0x${dst:4:2}" "0x${dst:2:2}" "$((16#${dst:0:2} + 1))"
  TrustedProxies=${TrustedProxies:+$TrustedProxies,}$bridge
done < /proc/net/route
test -n "$TrustedProxies"
export TrustedProxies
exec dotnet EasyPDM.Api.dll
