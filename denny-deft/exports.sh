# Use the actual Avahi name when a name collision changes the LAN certificate.
_deft_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DEFT_HOST="${_deft_host:-${DEVICE_DOMAIN_NAME}}"
unset _deft_host
export APP_DENNY_DEFT_DATABASE="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_DEFT_ACCESS="$(derive_entropy "app-${EXPORTS_APP_ID}-access")"
export APP_DENNY_DEFT_REFRESH="$(derive_entropy "app-${EXPORTS_APP_ID}-refresh")"
export APP_DENNY_DEFT_ENCRYPTION="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")"
