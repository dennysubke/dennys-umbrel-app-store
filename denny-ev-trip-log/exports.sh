# Use the mDNS name on the LAN certificate, including any Avahi collision suffix.
_ev_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_EV_TRIP_LOG_HOST="${_ev_host:-${DEVICE_DOMAIN_NAME}}"
unset _ev_host

export APP_DENNY_EV_TRIP_LOG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_EV_TRIP_LOG_WRITER="$(derive_entropy "app-${EXPORTS_APP_ID}-writer")"
export APP_DENNY_EV_TRIP_LOG_READER="$(derive_entropy "app-${EXPORTS_APP_ID}-reader")"
export APP_DENNY_EV_TRIP_LOG_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-vehicle-tokens")"
export APP_DENNY_EV_TRIP_LOG_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-phoenix")"
export APP_DENNY_EV_TRIP_LOG_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-live-view")"
export APP_DENNY_EV_TRIP_LOG_GRAFANA="$(derive_entropy "app-${EXPORTS_APP_ID}-grafana")"
export APP_DENNY_EV_TRIP_LOG_MQTT="$(derive_entropy "app-${EXPORTS_APP_ID}-mqtt")"
