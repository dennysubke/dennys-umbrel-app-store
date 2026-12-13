# Use the actual mDNS name on the LAN certificate for password reset and invitation links.
_nutritrace_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NUTRITRACE_HOST="${_nutritrace_host:-${DEVICE_DOMAIN_NAME}}"
unset _nutritrace_host
export APP_DENNY_NUTRITRACE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_NUTRITRACE_ENCRYPTION="$(derive_entropy "app-${EXPORTS_APP_ID}-tokens")"
