# Match the name on the Umbrel HTTPS certificate, including Avahi collision suffixes.
_paymenter_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PAYMENTER_HOST="${_paymenter_host:-${DEVICE_DOMAIN_NAME}}"
unset _paymenter_host

export APP_DENNY_PAYMENTER_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_PAYMENTER_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
export APP_DENNY_PAYMENTER_REDIS_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
