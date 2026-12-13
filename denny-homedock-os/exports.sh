# HomeDock checks the browser hostname before it opens a managed app.
_hdos_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HOMEDOCK_OS_HOST="${_hdos_name:-${DEVICE_DOMAIN_NAME}}"

# Only forward the reserved child ports on a private IPv4 interface.
_hdos_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
case "$_hdos_ip" in
  10.*|192.168.*|172.1[6-9].*|172.2[0-9].*|172.3[01].*) ;;
  *) _hdos_ip=$(ip -j -4 address show up scope global | jq -r '[.[] | select(.ifname | test("^(lo|docker|br-|veth)") | not) | .addr_info[].local | select(test("^(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])"))][0] // empty' || true) ;;
esac
export APP_DENNY_HOMEDOCK_OS_IP="$_hdos_ip"
unset _hdos_name _hdos_ip
