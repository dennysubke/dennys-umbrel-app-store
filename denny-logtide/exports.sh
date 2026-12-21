# Match the hostname on the device's HTTPS certificate even after an mDNS conflict.
_logtide_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LOGTIDE_HOST="${_logtide_host:-${DEVICE_DOMAIN_NAME}}"
unset _logtide_host

export APP_DENNY_LOGTIDE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_LOGTIDE_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-api-keys")"
