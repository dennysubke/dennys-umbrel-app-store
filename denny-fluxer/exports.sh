# Use the mDNS name on the LAN certificate, including any Avahi collision suffix.
_fluxer_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FLUXER_HOST="${_fluxer_host:-${DEVICE_DOMAIN_NAME}}"
unset _fluxer_host

# Route lookup only. LiveKit advertises the host address instead of a Docker IP.
_fluxer_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
if [ -z "$_fluxer_ip" ]; then
  _fluxer_ip=$(ip -j -4 address show up scope global 2>/dev/null | jq -r '[.[] | select(.ifname | test("^(lo|docker|br-|veth)") | not) | .addr_info[].local][0] // empty' || true)
fi
export APP_DENNY_FLUXER_LAN_IP="$_fluxer_ip"
unset _fluxer_ip
