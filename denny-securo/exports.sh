# Avahi may add a suffix when another device already uses the configured name.
_securo_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SECURO_HOST="${_securo_host:-${DEVICE_DOMAIN_NAME}}"
unset _securo_host

export APP_DENNY_SECURO_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-signing")"
export APP_DENNY_SECURO_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_SECURO_REDIS_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
