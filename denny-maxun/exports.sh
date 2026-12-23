# Use the actual hostname on Umbrel's LAN certificate, including any mDNS suffix.
_maxun_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MAXUN_HOST="${_maxun_host:-${DEVICE_DOMAIN_NAME}}"
unset _maxun_host

export APP_DENNY_MAXUN_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_MAXUN_STORAGE="$(derive_entropy "app-${EXPORTS_APP_ID}-storage" | cut -c1-40)"
export APP_DENNY_MAXUN_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_MAXUN_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_MAXUN_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption" | cut -c1-64)"
export APP_DENNY_MAXUN_BROWSER="$(derive_entropy "app-${EXPORTS_APP_ID}-browser")"
