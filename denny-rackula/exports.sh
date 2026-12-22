# Use the name on the local HTTPS certificate, including any Avahi suffix.
_rackula_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_RACKULA_HOST="${_rackula_host:-${DEVICE_DOMAIN_NAME}}"
unset _rackula_host
export APP_DENNY_RACKULA_WRITE_TOKEN="$(derive_entropy "app-${EXPORTS_APP_ID}-write-token")"
