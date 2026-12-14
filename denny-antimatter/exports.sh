# Use the host covered by the Umbrel LAN certificate, including mDNS suffixes.
_am_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ANTIMATTER_HOST="${_am_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _am_fqdn

# Ask the routing table which address to advertise for WebRTC. No packet is sent.
_am_addr=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
if [ -z "$_am_addr" ]; then
  _am_addr=$(ip -j -4 address show up scope global 2>/dev/null | jq -r '[.[] | select(.ifname | test("^(lo|docker|br-|veth)") | not) | .addr_info[].local][0] // empty' || true)
fi
export APP_DENNY_ANTIMATTER_ADDRESS="${_am_addr:-$APP_DENNY_ANTIMATTER_HOST}"
unset _am_addr
export APP_DENNY_ANTIMATTER_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_ANTIMATTER_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
