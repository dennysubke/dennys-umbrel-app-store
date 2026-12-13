# Match Umbrel's LAN certificate, including a possible mDNS collision suffix.
_oa_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENARCHIVER_HOST="${_oa_host:-${DEVICE_DOMAIN_NAME}}"
unset _oa_host

# Independent, stable secrets. The two encryption keys must be 32 bytes in hex.
export APP_DENNY_OPENARCHIVER_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_OPENARCHIVER_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_OPENARCHIVER_QUEUE="$(derive_entropy "app-${EXPORTS_APP_ID}-queue")"
export APP_DENNY_OPENARCHIVER_SEARCH="$(derive_entropy "app-${EXPORTS_APP_ID}-search")"
export APP_DENNY_OPENARCHIVER_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_OPENARCHIVER_CREDENTIALS="$(derive_entropy "app-${EXPORTS_APP_ID}-credentials" | cut -c1-64)"
export APP_DENNY_OPENARCHIVER_STORAGE="$(derive_entropy "app-${EXPORTS_APP_ID}-storage" | cut -c1-64)"
