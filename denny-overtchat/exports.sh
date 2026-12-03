# Avahi may advertise a suffixed name if two devices share a hostname.
_overtchat_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OVERTCHAT_HOST="${_overtchat_mdns:-${DEVICE_DOMAIN_NAME}}"
export APP_DENNY_OVERTCHAT_SEARCH_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-search")"
unset _overtchat_mdns
