# Use the mDNS name on the local TLS certificate, including Avahi conflict suffixes.
_jitsi_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_JITSI_MEET_HOST="${_jitsi_name:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"

# Ask the local routing table for the host address. No packet leaves the device.
_jitsi_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
if [ -z "$_jitsi_ip" ]; then
  _jitsi_ip=$(ip -j -4 address show up scope global | jq -r '[.[] | select(.ifname | test("^(lo|docker|br-|veth)") | not) | .addr_info[].local][0] // empty' || true)
fi
export APP_DENNY_JITSI_MEET_IP="$_jitsi_ip"
export APP_DENNY_JITSI_MEET_FOCUS="$(derive_entropy "app-${EXPORTS_APP_ID}-jicofo")"
export APP_DENNY_JITSI_MEET_BRIDGE="$(derive_entropy "app-${EXPORTS_APP_ID}-jvb")"
unset _jitsi_name _jitsi_ip
