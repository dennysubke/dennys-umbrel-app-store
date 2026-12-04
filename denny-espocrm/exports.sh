# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_espo_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ESPOCRM_HOST="${_espo_host:-${DEVICE_DOMAIN_NAME}}"
unset _espo_host
export APP_DENNY_ESPOCRM_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_ESPOCRM_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
