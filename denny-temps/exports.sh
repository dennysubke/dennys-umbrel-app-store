# Use independent per-installation credentials. Temps enforces all four character classes.
export APP_DENNY_TEMPS_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
_temps_password=$(derive_entropy "app-${EXPORTS_APP_ID}-initial-admin")
export APP_DENNY_TEMPS_ADMIN="${_temps_password:+T1!a${_temps_password}}"
unset _temps_password

# Project traffic must never default to a wildcard or public bind.
_temps_ip=$(ip -j -4 route get 192.0.2.1 2>/dev/null | jq -r '.[0] | .prefsrc // .src // empty' || true)
case "$_temps_ip" in
  10.*|192.168.*|172.1[6-9].*|172.2[0-9].*|172.3[01].*) ;;
  *) _temps_ip=$(ip -j -4 address show up scope global | jq -r '[.[] | select(.ifname | test("^(lo|docker|br-|veth)") | not) | .addr_info[].local | select(test("^(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])"))][0] // empty' || true) ;;
esac
export APP_DENNY_TEMPS_IP="$_temps_ip"
unset _temps_ip
