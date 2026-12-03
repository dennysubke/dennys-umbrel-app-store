# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_alexandrie_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ALEXANDRIE_HOST="${_alexandrie_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _alexandrie_mdns
export APP_DENNY_ALEXANDRIE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_ALEXANDRIE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-user")"
export APP_DENNY_ALEXANDRIE_DB_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-root")"
export APP_DENNY_ALEXANDRIE_S3="$(derive_entropy "app-${EXPORTS_APP_ID}-s3" | cut -c1-40)"
