# Use the actual mDNS name on the LAN, including Avahi's conflict suffix.
_wishlist_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_WISHLIST_HOST="${_wishlist_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _wishlist_fqdn
