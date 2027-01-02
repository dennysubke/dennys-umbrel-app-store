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
# Finalizing the wizard clears Laravel's CLI-built configuration cache.
# Retain PHP-FPM clear_env=yes; expose only these non-secret settings.
pool=/tpls/etc/php84/php-fpm.d/www.conf
grep -qx '\[www\]' "$pool"
for name in APP_TRUSTED_PROXIES SESSION_COOKIE SESSION_SECURE_COOKIE SESSION_DRIVER REDIS_HOST CACHE_DRIVER; do
    line="env[$name] = \$$name"
    grep -Fqx "$line" "$pool" || printf '\n%s\n' "$line" >>"$pool"
done
exec /init
