# Use the mDNS name on the local Umbrel certificate, including collision suffixes.
_had_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HAD_HOST="${_had_name:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _had_name
# Advertise the LAN address for WebRTC. This only queries the local routing table.
export APP_DENNY_HAD_LAN_IP="$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)"
