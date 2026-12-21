_nomad_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NOMAD_HOST="${_nomad_host:-${DEVICE_DOMAIN_NAME}}"
unset _nomad_host
export APP_DENNY_NOMAD_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_NOMAD_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-db")"
export APP_DENNY_NOMAD_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-db-admin")"
export APP_DENNY_NOMAD_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
