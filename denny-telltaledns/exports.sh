# Route lookup only. Never publish DNS on a wildcard or public address.
_td_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
case "$_td_ip" in
    10.*|192.168.*|172.1[6-9].*|172.2[0-9].*|172.3[01].*) ;;
    *) _td_ip=$(ip -j -4 address show up scope global | jq -r '
        [.[] | select(.ifname | test("^(lo|docker|br-|veth|virbr|tun|tap|wg|tailscale)") | not)
         | .addr_info[].local | select(test("^(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])"))][0] // empty' || true) ;;
esac
export APP_DENNY_TELLTALEDNS_IP="$_td_ip"

# Umbrel reads these exports again after pre-start. Accept only the two DNS ports.
_td_file="${EXPORTS_APP_DATA_DIR}/dns-port"
_td_port=53
if [ -f "$_td_file" ] && [ ! -L "$_td_file" ]; then
    _td_port=$(head -c 6 "$_td_file")
    case "$_td_port" in 53|5453) ;; *) _td_port="" ;; esac
fi
export APP_DENNY_TELLTALEDNS_PORT="$_td_port"
unset _td_ip _td_file _td_port
