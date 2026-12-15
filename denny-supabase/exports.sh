# Sourced by umbrelOS. Only the image choice reads persistent state.
_supabase_entropy() {
  derive_entropy "app-denny-supabase-seed-$1"
}

_supabase_b64() {
  openssl base64 -A | tr '+/' '-_' | tr -d '='
}

_supabase_jwt() {
  # Stable issuance/expiry, independent of the time this file is sourced.
  local header payload signature
  header=$(printf '%s' '{"alg":"HS256","typ":"JWT"}' | _supabase_b64)
  payload=$(printf '{"role":"%s","iss":"supabase","iat":1793404800,"exp":2114380800}' "$1" | _supabase_b64)
  signature=$(printf '%s.%s' "$header" "$payload" | openssl dgst -sha256 -binary -hmac "$APP_SUPABASE_JWT" | _supabase_b64)
  printf '%s.%s.%s' "$header" "$payload" "$signature"
}

_supabase_key() {
  local prefix checksum
  prefix="sb_${1}_$( _supabase_entropy "api-$1" | openssl dgst -sha256 -binary | _supabase_b64 | cut -c1-22 )"
  checksum=$(printf 'supabase-self-hosted|%s' "$prefix" | openssl dgst -sha256 -binary | _supabase_b64 | cut -c1-8)
  printf '%s_%s' "$prefix" "$checksum"
}

_supabase_domain=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_SUPABASE_URL="https://${_supabase_domain:-${DEVICE_DOMAIN_NAME:-umbrel.local}}:53000"

# Never start PG17 on a PG15 cluster. prepare also checks the on-disk major
# inside the mount, including when a storage move or restore changed its path.
_supabase_version=17
for _supabase_path in "${EXPORTS_APP_DATA_DIR}/state/db/PG_VERSION" "${EXPORTS_APP_DIR}/volumes/db/data/PG_VERSION"; do
  if [[ -f "$_supabase_path" ]]; then
    _supabase_version=$(cat "$_supabase_path")
    break
  fi
done
# Umbrel pulls the raw image references before it resolves Compose variables.
# Expose the two pinned images as mutually exclusive profiles in this app only.
if [[ "$EXPORTS_APP_ID" == denny-supabase ]]; then
  case "$_supabase_version" in
    15) export COMPOSE_PROFILES=pg15 ;;
    *)  export COMPOSE_PROFILES=pg17 ;;
  esac
fi

APP_SUPABASE_DB=$(_supabase_entropy database)
APP_SUPABASE_JWT=$(_supabase_entropy jwt)
APP_SUPABASE_ANON=$(_supabase_jwt anon)
APP_SUPABASE_SERVICE=$(_supabase_jwt service_role)
APP_SUPABASE_PUBLISHABLE=$(_supabase_key publishable)
APP_SUPABASE_SECRET=$(_supabase_key secret)
APP_SUPABASE_META=$(_supabase_entropy meta)
APP_SUPABASE_REALTIME=$(_supabase_entropy realtime)
APP_SUPABASE_CIPHER=$(_supabase_entropy realtime-cipher | cut -c1-16)
APP_SUPABASE_POOL=$(_supabase_entropy pool)
APP_SUPABASE_VAULT=$(_supabase_entropy pool-vault | cut -c1-32)
APP_SUPABASE_S3_ID=$(_supabase_entropy s3-id | cut -c1-32)
APP_SUPABASE_S3_KEY=$(_supabase_entropy s3-key)
export APP_SUPABASE_DB APP_SUPABASE_JWT APP_SUPABASE_ANON APP_SUPABASE_SERVICE
export APP_SUPABASE_PUBLISHABLE APP_SUPABASE_SECRET APP_SUPABASE_META
export APP_SUPABASE_REALTIME APP_SUPABASE_CIPHER APP_SUPABASE_POOL APP_SUPABASE_VAULT
export APP_SUPABASE_S3_ID APP_SUPABASE_S3_KEY
unset _supabase_domain _supabase_path _supabase_version
unset -f _supabase_entropy _supabase_b64 _supabase_jwt _supabase_key
