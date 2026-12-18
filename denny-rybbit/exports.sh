# Match the name on the local HTTPS certificate, including any Avahi suffix.
_rybbit_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_RYBBIT_HOST="${_rybbit_host:-${DEVICE_DOMAIN_NAME}}"
unset _rybbit_host

# Use a different installation-specific secret for each service and SQL role.
export APP_DENNY_RYBBIT_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-auth")"
export APP_DENNY_RYBBIT_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_RYBBIT_CH="$(derive_entropy "app-${EXPORTS_APP_ID}-clickhouse")"
export APP_DENNY_RYBBIT_QUERY="$(derive_entropy "app-${EXPORTS_APP_ID}-query")"
export APP_DENNY_RYBBIT_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
