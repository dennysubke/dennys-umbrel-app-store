# Use the actual mDNS name on the LAN, including Avahi's conflict suffix.
_metabase_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_METABASE_HOST="${_metabase_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _metabase_fqdn

export APP_DENNY_METABASE_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_METABASE_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"
export APP_DENNY_METABASE_ENCRYPTION_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-connections")"
