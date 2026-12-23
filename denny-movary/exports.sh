# Use the local hostname on Umbrel's HTTPS certificate, including any Avahi suffix.
_movary_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MOVARY_HOST="${_movary_host:-${DEVICE_DOMAIN_NAME}}"
unset _movary_host

# Movary requires a stable key encoded as 64 hexadecimal characters.
export APP_DENNY_MOVARY_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-application")"
