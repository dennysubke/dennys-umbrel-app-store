# Match the LAN certificate even if Avahi had to resolve a name collision.
_spliit_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SPLIIT_HOST="${_spliit_name:-${DEVICE_DOMAIN_NAME}}"
unset _spliit_name

export APP_DENNY_SPLIIT_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_SPLIIT_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"
export APP_DENNY_SPLIIT_CRON="$(derive_entropy "app-${EXPORTS_APP_ID}-cron")"
