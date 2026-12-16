# Use the actual Avahi hostname (including any suffix assigned after a collision).
_passbolt_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PASSBOLT_HOST="${_passbolt_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _passbolt_fqdn
export APP_DENNY_PASSBOLT_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-database")"
export APP_DENNY_PASSBOLT_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-database-root")"
export APP_DENNY_PASSBOLT_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-cake-salt")"
