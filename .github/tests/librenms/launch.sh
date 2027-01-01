#!/bin/sh
set -eu
# Trust only the Umbrel proxy on this package's private frontend.
for attempt in $(seq 1 60); do
    if address=$(php -r '$ip = gethostbyname("app_proxy"); if (!filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)) exit(1); echo $ip;'); then
        export APP_TRUSTED_PROXIES="$address"
        exec /init
    fi
    sleep 1
done
echo 'App proxy not available' >&2
exit 1
