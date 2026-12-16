# Avahi may have chosen a conflict suffix. Use that name for the Umbrel UI.
_hs_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HEADSCALE_HOST="${_hs_fqdn:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
# A route lookup selects a local address without sending a packet. In
# particular, do not give clients a Docker address or require mDNS support.
_hs_ip=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i=1;i<NF;i++) if ($i=="src") {print $(i+1); exit}}' || true)
_hs_url=$(yq -r '.server_url // ""' "${EXPORTS_APP_DIR}/config/config.yaml" 2>/dev/null || true)
case "$_hs_url" in
  ""|http://umbrel.local:37070)
    _hs_url="http://${_hs_ip:-$APP_DENNY_HEADSCALE_HOST}:37070" ;;
esac
export APP_DENNY_HEADSCALE_URL="${_hs_url%/}"
export APP_DENNY_HEADSCALE_COOKIE="$(derive_entropy "app-${EXPORTS_APP_ID}-headplane-cookie" | cut -c1-32)"
unset _hs_fqdn _hs_url _hs_ip
