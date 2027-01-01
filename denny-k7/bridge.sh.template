#!/bin/bash
set -eu
# Docker allocates the first host address on each of our two automatic
# bridge networks. Ingress can reach either one, including the internal
# bridge which has no default route. Never trust a whole private CIDR.
i=0
while read -r dev dst via flags ref use metric mask rest; do
  [[ $dev == eth* && $dst =~ ^[[:xdigit:]]{8}$ && $via == 00000000 && $mask != 00000000 && $mask != FFFFFFFF ]] || continue
  printf -v gateway '%d.%d.%d.%d' "0x${dst:6:2}" "0x${dst:4:2}" "0x${dst:2:2}" "$((16#${dst:0:2}+1))"
  export "Security__KnownProxies__${i}=$gateway"
  i=$((i+1))
done < /proc/net/route
[[ $i == 2 ]] || { echo 'Expected two Docker bridge routes' >&2; exit 1; }
# Do not let the bootstrap logger print the single-use setup token.
exec /entrypoint.sh '--Serilog:MinimumLevel:Override:K7.Server.Infrastructure.Database.Context.Data.ApplicationDbContextInitializer=Error' "$@"
