# Use the same name as Umbrel's LAN certificate, including any Avahi suffix.
_onyx_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ONYX_HOST="${_onyx_host:-${DEVICE_DOMAIN_NAME}}"
unset _onyx_host

# Derive a separate stable secret per purpose. Empty values fail in Compose.
_onyx_secret() {
  local value
  value=$(derive_entropy "app-${EXPORTS_APP_ID}-$1") || return 1
  [ -n "$value" ] || return 1
  printf '%s' "$value" | openssl dgst -sha256 -binary | od -An -v -tx1 | tr -d ' \n'
}
export APP_DENNY_ONYX_DB="$(_onyx_secret postgres)"
export APP_DENNY_ONYX_AUTH="$(_onyx_secret session)"
export APP_DENNY_ONYX_KEY="$(_onyx_secret credentials)"
export APP_DENNY_ONYX_REDIS="$(_onyx_secret redis)"
export APP_DENNY_ONYX_INDEX="$(_onyx_secret search)"
unset -f _onyx_secret
