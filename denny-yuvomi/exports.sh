# Use the mDNS name on the Umbrel HTTPS certificate for passkeys and invitation links.
_yuvomi_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_YUVOMI_HOST="${_yuvomi_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _yuvomi_mdns
