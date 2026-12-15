# Use the same hostname as the LAN certificate, including mDNS collision suffixes.
_snapotter_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SNAPOTTER_HOST="${_snapotter_name:-${DEVICE_DOMAIN_NAME}}"
unset _snapotter_name

# Keep database ownership, runtime access, queue and cookie secrets independent.
export APP_DENNY_SNAPOTTER_OWNER="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-owner")"
export APP_DENNY_SNAPOTTER_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-runtime")"
export APP_DENNY_SNAPOTTER_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_SNAPOTTER_COOKIE="$(derive_entropy "app-${EXPORTS_APP_ID}-cookie")"
