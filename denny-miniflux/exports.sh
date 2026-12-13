# Use the hostname covered by Umbrel's LAN certificate, including mDNS suffixes.
_miniflux_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MINIFLUX_HOST="${_miniflux_host:-${DEVICE_DOMAIN_NAME}}"
unset _miniflux_host
export APP_DENNY_MINIFLUX_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_MINIFLUX_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_MINIFLUX_MEDIA="$(derive_entropy "app-${EXPORTS_APP_ID}-media")"
