# Use the LAN certificate name even if Avahi had to resolve a name collision.
_zitadel_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ZITADEL_HOST="${_zitadel_host:-${DEVICE_DOMAIN_NAME}}"
unset _zitadel_host

# The master key must stay exactly 32 characters across restarts and upgrades.
export APP_DENNY_ZITADEL_MASTER="$(derive_entropy "app-${EXPORTS_APP_ID}-master" | cut -c1-32)"
export APP_DENNY_ZITADEL_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-login-session")"
export APP_DENNY_ZITADEL_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-database-admin")"
export APP_DENNY_ZITADEL_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
