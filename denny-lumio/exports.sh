export APP_DENNY_LUMIO_REVISION="398e76df81ddcd34dd9db6ee1a4eb8937f3255ee"
export APP_DENNY_LUMIO_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_LUMIO_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_LUMIO_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_LUMIO_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_LUMIO_ACCESS="$(derive_entropy "app-${EXPORTS_APP_ID}-access" | cut -c1-20)"
export APP_DENNY_LUMIO_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-secret" | cut -c1-40)"

# S3 signatures include the port. Use the actual host on the LAN certificate.
_lumio_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
_lumio_port=$(yq '.port' "${EXPORTS_APP_DIR}/umbrel-app.yml")
export APP_DENNY_LUMIO_AUTHORITY="${_lumio_host:-${DEVICE_DOMAIN_NAME}}:${_lumio_port}"
_lumio_settings="${EXPORTS_APP_DIR}/docker-compose.umbrel-user-settings.yml"
if [ -f "$_lumio_settings" ]; then
  _lumio_url=$(yq '.services.api.environment.LUMIO_PUBLIC_ORIGIN // ""' "$_lumio_settings")
  if printf '%s' "$_lumio_url" | grep -Eq '^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?/?$'; then
    _lumio_url=${_lumio_url#https://}
    export APP_DENNY_LUMIO_AUTHORITY="${_lumio_url%/}"
  fi
fi
unset _lumio_host _lumio_port _lumio_settings _lumio_url
