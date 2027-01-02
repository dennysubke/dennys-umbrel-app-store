# Derive distinct, URL-safe database passwords for this installation.
_myfin_secret() {
  local value
  value=$(derive_entropy "app-${EXPORTS_APP_ID}-$1") || return 1
  [ -n "$value" ] || return 1
  printf '%s' "$value" | openssl dgst -sha256 -binary | od -An -v -tx1 | tr -d ' \n'
}
export APP_DENNY_MYFIN_DB="$(_myfin_secret database)"
export APP_DENNY_MYFIN_ROOT="$(_myfin_secret mysql-admin)"
unset -f _myfin_secret
