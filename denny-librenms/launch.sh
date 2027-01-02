#!/bin/sh
set -eu
# umbrelOS 2.1 runs its gateway on the host. Trust the host end of
# each automatically allocated Docker bridge, never an entire subnet.
bridges() {
    awk '
    function byte(h,    n) {
        n = "0123456789ABCDEF"
        return 16*(index(n,substr(h,1,1))-1)+index(n,substr(h,2,1))-1
    }
    function address(h,delta) {
        return byte(substr(h,7,2)) "." byte(substr(h,5,2)) "." byte(substr(h,3,2)) "." (byte(substr(h,1,2))+delta)
    }
    $1 ~ /^eth[0-9]+$/ && $2 == "00000000" && $3 != "00000000" { hosts[address($3,0)]=1 }
    $1 ~ /^eth[0-9]+$/ && $2 != "00000000" && $3 == "00000000" && $8 != "FFFFFFFF" { hosts[address($2,1)]=1 }
    END { for (h in hosts) { printf "%s%s",sep,h; sep="," } }
    '
}
APP_TRUSTED_PROXIES=$(bridges </proc/net/route)
: "${APP_TRUSTED_PROXIES:?Docker bridge missing}"
export APP_TRUSTED_PROXIES
exec /init
