# Match the name on the local HTTPS certificate, including mDNS collision suffixes.
_sharkord_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SHARKORD_HOST="${_sharkord_host:-${DEVICE_DOMAIN_NAME}}"

# Advertise the host's LAN address instead of Docker's bridge address. The
# route lookup uses a documentation address and sends no network traffic.
_sharkord_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
if [[ -z "$_sharkord_ip" ]]; then
  _sharkord_ip=$(ip -j -4 addr show up scope global 2>/dev/null | jq -r '[.[] | select(.ifname | test("^(docker|br-|veth|tun|tailscale)") | not) | .addr_info[].local][0] // empty' || true)
fi
export APP_DENNY_SHARKORD_LAN_IP="$_sharkord_ip"
unset _sharkord_host _sharkord_ip
