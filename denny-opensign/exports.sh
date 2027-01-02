# OpenSign uses an absolute origin in file links. Match Umbrel's LAN certificate.
_opensign_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENSIGN_HOST="${_opensign_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _opensign_fqdn

# Hex keeps the per-service credentials safe in connection strings.
_opensign_secret() {
  local value
  value=$(derive_entropy "app-${EXPORTS_APP_ID}-$1") || return 1
  [ -n "$value" ] || return 1
  printf '%s' "$value" | openssl dgst -sha256 -binary | od -An -v -tx1 | tr -d ' \n'
}
export APP_DENNY_OPENSIGN_MASTER="$(_opensign_secret parse)"
export APP_DENNY_OPENSIGN_DB="$(_opensign_secret database)"
export APP_DENNY_OPENSIGN_ROOT="$(_opensign_secret mongo-admin)"
unset -f _opensign_secret
