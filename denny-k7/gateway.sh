#!/bin/bash
set -eu
while read -r dev dst via rest; do
  if [[ $dev == eth* && $dst == 00000000 && $via =~ ^[0-9A-Fa-f]{8}$ && $via != 00000000 ]]; then
    printf -v gateway '%d.%d.%d.%d' "0x${via:6:2}" "0x${via:4:2}" "0x${via:2:2}" "0x${via:0:2}"
    export Security__KnownProxies__0="$gateway"
    break
  fi
done < /proc/net/route
: "${Security__KnownProxies__0:?Missing bridge gateway}"
# Do not let the bootstrap logger print the single-use setup token.
exec /entrypoint.sh '--Serilog:MinimumLevel:Override:K7.Server.Infrastructure.Database.Context.Data.ApplicationDbContextInitializer=Error' "$@"
