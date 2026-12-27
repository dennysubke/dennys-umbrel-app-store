# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_vanilla_cookbook_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_VANILLA_COOKBOOK_HOST="${_vanilla_cookbook_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _vanilla_cookbook_host
