# Match the name on Umbrel's LAN certificate, including mDNS collision suffixes.
_pangolin_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PANGOLIN_HOST="${_pangolin_host:-${DEVICE_DOMAIN_NAME}}"
unset _pangolin_host
export APP_DENNY_PANGOLIN_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-server")"
export APP_DENNY_PANGOLIN_PROVIDER="$(derive_entropy "app-${EXPORTS_APP_ID}-provider")"
