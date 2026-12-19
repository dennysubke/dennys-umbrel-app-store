# Resolve the LAN name on the Umbrel HTTPS certificate, including Avahi suffixes.
_appflowy_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_APPFLOWY_HOST="${_appflowy_host:-${DEVICE_DOMAIN_NAME}}"
unset _appflowy_host

export APP_DENNY_APPFLOWY_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_APPFLOWY_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-gotrue")"
export APP_DENNY_APPFLOWY_S3="$(derive_entropy "app-${EXPORTS_APP_ID}-storage")"
