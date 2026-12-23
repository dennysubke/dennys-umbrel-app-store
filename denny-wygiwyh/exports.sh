# Use the mDNS name covered by the Umbrel HTTPS certificate.
_wygiwyh_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_WYGIWYH_HOST="${_wygiwyh_host:-${DEVICE_DOMAIN_NAME}}"
unset _wygiwyh_host

export APP_DENNY_WYGIWYH_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"
export APP_DENNY_WYGIWYH_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_WYGIWYH_POSTGRES="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
