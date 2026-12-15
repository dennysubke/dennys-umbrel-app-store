# Use the mDNS name covered by the Umbrel certificate, including collision suffixes.
_openathlete_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENATHLETE_HOST="${_openathlete_host:-${DEVICE_DOMAIN_NAME}}"
unset _openathlete_host
export APP_DENNY_OPENATHLETE_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-database-admin")"
export APP_DENNY_OPENATHLETE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database-user")"
export APP_DENNY_OPENATHLETE_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_OPENATHLETE_PEPPER="$(derive_entropy "app-${EXPORTS_APP_ID}-hash-pepper")"
export APP_DENNY_OPENATHLETE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
