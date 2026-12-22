# Use the hostname on Umbrel's LAN certificate, including any mDNS suffix.
_grm_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_GRM_HOST="${_grm_host:-${DEVICE_DOMAIN_NAME}}"
unset _grm_host
export APP_DENNY_GRM_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
