# Follow the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_flarum_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FLARUM_HOST="${_flarum_host:-${DEVICE_DOMAIN_NAME}}"
unset _flarum_host
export APP_DENNY_FLARUM_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_FLARUM_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
