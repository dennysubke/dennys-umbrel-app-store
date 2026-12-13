# Query the kernel's preferred LAN IPv4 without sending an internet packet.
_hypersomnia_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
if [[ -z "$_hypersomnia_ip" ]]; then
  _hypersomnia_ip=$(ip -j -4 addr show up scope global 2>/dev/null | jq -r '[.[] | select(.ifname | test("^(docker|br-|veth|tun|tailscale)") | not) | .addr_info[].local][0] // empty' || true)
fi
export APP_DENNY_HYPERSOMNIA_ADDRESS="$_hypersomnia_ip"
unset _hypersomnia_ip
