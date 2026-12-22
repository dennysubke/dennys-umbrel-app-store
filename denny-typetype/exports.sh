# Match the name on the Umbrel HTTPS certificate, including an mDNS collision suffix.
_typetype_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TYPETYPE_HOST="${_typetype_host:-${DEVICE_DOMAIN_NAME}}"
unset _typetype_host

# Each purpose has a separate, stable secret derived by Umbrel.
export APP_DENNY_TYPETYPE_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_TYPETYPE_API_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-server-db")"
export APP_DENNY_TYPETYPE_DL_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-downloader-db")"
export APP_DENNY_TYPETYPE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_TYPETYPE_YOUTUBE="$(derive_entropy "app-${EXPORTS_APP_ID}-youtube")"
export APP_DENNY_TYPETYPE_BILIBILI="$(derive_entropy "app-${EXPORTS_APP_ID}-bilibili")"
export APP_DENNY_TYPETYPE_PLUGINS="$(derive_entropy "app-${EXPORTS_APP_ID}-plugins")"
export APP_DENNY_TYPETYPE_LIVE="$(derive_entropy "app-${EXPORTS_APP_ID}-live")"
export APP_DENNY_TYPETYPE_SIGNING="$(derive_entropy "app-${EXPORTS_APP_ID}-signing")"
export APP_DENNY_TYPETYPE_TWITCH="$(derive_entropy "app-${EXPORTS_APP_ID}-twitch")"
