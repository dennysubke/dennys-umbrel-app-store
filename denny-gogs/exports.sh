# Use the actual host covered by the Umbrel LAN certificate, including Avahi suffixes.
_gogs_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_GOGS_HOST="${_gogs_host:-${DEVICE_DOMAIN_NAME}}"
unset _gogs_host
