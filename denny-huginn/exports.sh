# Match the name on the Umbrel LAN certificate, including any Avahi suffix.
_huginn_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HUGINN_HOST="${_huginn_host:-${DEVICE_DOMAIN_NAME}}"
unset _huginn_host
export APP_DENNY_HUGINN_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-rails")"
export APP_DENNY_HUGINN_INVITE="$(derive_entropy "app-${EXPORTS_APP_ID}-invite")"
export APP_DENNY_HUGINN_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql")"
export APP_DENNY_HUGINN_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-root")"
