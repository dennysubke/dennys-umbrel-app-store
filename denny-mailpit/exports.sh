# The SMTP receiver is separate from Umbrel's authenticated HTTP gateway.
# Prefer the private IPv4 address used by the default route. A route lookup
# to a documentation address sends no packets. Skip container and VPN links.
_mailpit_src=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0].prefsrc // empty' || true)
_mailpit_ip=$(ip -j -4 addr show up scope global 2>/dev/null | jq -r --arg src "$_mailpit_src" '
  [.[] | select(.ifname | test("^(lo$|docker|br-|veth|tun|tap|tailscale|wg[0-9])") | not)
   | .addr_info[].local
   | select(test("^(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])"))]
  | (map(select(. == $src))[0] // .[0] // empty)' || true)
# Never bind to a public address or all interfaces, even on IPv6-only hosts.
export APP_DENNY_MAILPIT_IP="${_mailpit_ip:-127.0.0.1}"
unset _mailpit_src _mailpit_ip
