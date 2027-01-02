# Use the host on the Umbrel HTTPS certificate, including an Avahi suffix.
_andesine_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ANDESINE_HOST="${_andesine_host:-${DEVICE_DOMAIN_NAME}}"
unset _andesine_host

# Each purpose has its own stable, installation-specific key. An empty
# derivation must fail interpolation instead of yielding a shared constant.
_andesine_secret() {
  local value
  value=$(derive_entropy "app-${EXPORTS_APP_ID}-$1") || return 1
  [ -n "$value" ] || return 1
  if [ "${2:-}" = base64 ]; then
    printf '%s' "$value" | openssl dgst -sha256 -binary | openssl base64 -A
  else
    printf '%s' "$value" | openssl dgst -sha256 -binary | od -An -v -tx1 | tr -d ' \n'
  fi
}
export APP_DENNY_ANDESINE_DB="$(_andesine_secret postgres)"
export APP_DENNY_ANDESINE_AUTH="$(_andesine_secret auth)"
export APP_DENNY_ANDESINE_KEY="$(_andesine_secret encryption base64)"
export APP_DENNY_ANDESINE_REDIS="$(_andesine_secret redis)"
export APP_DENNY_ANDESINE_QUEUE="$(_andesine_secret queue)"
export APP_DENNY_ANDESINE_SEARCH="$(_andesine_secret search)"
export APP_DENNY_ANDESINE_RPC="$(_andesine_secret garage-rpc)"
export APP_DENNY_ANDESINE_ID="$(_andesine_secret garage-key | cut -c1-32)"
export APP_DENNY_ANDESINE_S3="$(_andesine_secret garage-secret)"
unset -f _andesine_secret
