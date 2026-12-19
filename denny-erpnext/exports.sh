# Use the hostname on Umbrel's LAN certificate, including any Avahi suffix.
_erp_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ERPNEXT_HOST="${_erp_host:-${DEVICE_DOMAIN_NAME}}"
unset _erp_host
export APP_DENNY_ERPNEXT_DATABASE="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_ERPNEXT_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"
