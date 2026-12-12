# Use the host covered by the Umbrel LAN certificate, including any mDNS suffix.
_zulip_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ZULIP_HOST="${_zulip_host:-${DEVICE_DOMAIN_NAME}}"
unset _zulip_host
export APP_DENNY_ZULIP_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_ZULIP_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_ZULIP_CACHE="$(derive_entropy "app-${EXPORTS_APP_ID}-memcached")"
export APP_DENNY_ZULIP_QUEUE="$(derive_entropy "app-${EXPORTS_APP_ID}-rabbitmq")"
export APP_DENNY_ZULIP_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
