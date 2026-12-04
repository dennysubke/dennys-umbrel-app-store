export APP_DENNY_QRDX_REVISION="12caedd41121c7db69d3fe13fe5e5d8128bb6c14"
export APP_DENNY_QRDX_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_QRDX_INTEGRATIONS="$(derive_entropy "app-${EXPORTS_APP_ID}-integrations")"

# Next.js embeds the origin in the browser bundle. Use the same origin for
# the build, the running server, short links and Better Auth callbacks.
_qrdx_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
_qrdx_port=$(yq -r '.port' "${EXPORTS_APP_DIR}/umbrel-app.yml")
export APP_DENNY_QRDX_ORIGIN="https://${_qrdx_host:-${DEVICE_DOMAIN_NAME}}:${_qrdx_port}"
_qrdx_settings="${EXPORTS_APP_DIR}/docker-compose.umbrel-user-settings.yml"
if [ -f "$_qrdx_settings" ]; then
  _qrdx_origin=$(yq -r '.services.web.environment.QRDX_PUBLIC_ORIGIN // ""' "$_qrdx_settings")
  if [ -n "$_qrdx_origin" ]; then
    export APP_DENNY_QRDX_ORIGIN="${_qrdx_origin%/}"
  fi
fi
unset _qrdx_host _qrdx_port _qrdx_settings _qrdx_origin
