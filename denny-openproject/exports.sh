# Use the actual hostname covered by Umbrel's LAN certificate.
_openproject_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENPROJECT_HOST="${_openproject_host:-${DEVICE_DOMAIN_NAME}}"
unset _openproject_host
export APP_DENNY_OPENPROJECT_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-database-admin")"
export APP_DENNY_OPENPROJECT_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_OPENPROJECT_RAILS="$(derive_entropy "app-${EXPORTS_APP_ID}-rails")"
export APP_DENNY_OPENPROJECT_COLLAB="$(derive_entropy "app-${EXPORTS_APP_ID}-collaboration")"
