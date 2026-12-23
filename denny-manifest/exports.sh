# Use the actual LAN certificate name, including any mDNS conflict suffix.
_manifest_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MANIFEST_HOST="${_manifest_host:-${DEVICE_DOMAIN_NAME}}"
unset _manifest_host

export APP_DENNY_MANIFEST_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_MANIFEST_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_MANIFEST_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")"
