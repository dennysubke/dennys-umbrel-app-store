# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_dolibarr_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DOLIBARR_HOST="${_dolibarr_host:-${DEVICE_DOMAIN_NAME}}"
unset _dolibarr_host
export APP_DENNY_DOLIBARR_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_DOLIBARR_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
export APP_DENNY_DOLIBARR_CRON_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-cron")"
