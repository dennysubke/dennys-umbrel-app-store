# The mDNS name includes collision suffixes and matches Umbrel's LAN certificate.
_initiative_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_INITIATIVE_HOST="${_initiative_host:-${DEVICE_DOMAIN_NAME}}"
unset _initiative_host
export APP_DENNY_INITIATIVE_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_INITIATIVE_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")"
