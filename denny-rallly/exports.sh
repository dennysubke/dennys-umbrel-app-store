# Use the mDNS name on Umbrel's HTTPS certificate, including collision suffixes.
_rallly_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_RALLLY_HOST="${_rallly_host:-${DEVICE_DOMAIN_NAME}}"
unset _rallly_host
export APP_DENNY_RALLLY_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_RALLLY_RPC="$(derive_entropy "app-${EXPORTS_APP_ID}-garage-rpc")"
export APP_DENNY_RALLLY_KEY_ID="$(derive_entropy "app-${EXPORTS_APP_ID}-garage-key-id" | cut -c1-32)"
export APP_DENNY_RALLLY_KEY_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-garage-key-secret")"
