# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_mixpost_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MIXPOST_HOST="${_mixpost_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _mixpost_host

# Laravel expects exactly 32 bytes after decoding the application key.
_mixpost_id="app-${EXPORTS_APP_ID}-seed"
_mixpost_key=$(derive_entropy "${_mixpost_id}-laravel")
export APP_DENNY_MIXPOST_KEY="base64:$(printf '%s' "${_mixpost_key}" | openssl dgst -sha256 -binary | openssl base64 -A)"
export APP_DENNY_MIXPOST_DB="$(derive_entropy "${_mixpost_id}-mysql")"
export APP_DENNY_MIXPOST_ROOT="$(derive_entropy "${_mixpost_id}-mysql-root")"
export APP_DENNY_MIXPOST_REDIS="$(derive_entropy "${_mixpost_id}-redis")"
unset _mixpost_id _mixpost_key
