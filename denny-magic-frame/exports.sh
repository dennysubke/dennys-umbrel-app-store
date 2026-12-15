# Use the same hostname as the LAN certificate, including mDNS collision suffixes.
_magic_frame_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MAGIC_FRAME_HOST="${_magic_frame_name:-${DEVICE_DOMAIN_NAME}}"
unset _magic_frame_name

export APP_DENNY_MAGIC_FRAME_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_MAGIC_FRAME_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"
export APP_DENNY_MAGIC_FRAME_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
