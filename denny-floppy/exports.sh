# Match the LAN certificate even if Avahi had to resolve a name collision.
_floppy_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FLOPPY_HOST="${_floppy_name:-${DEVICE_DOMAIN_NAME}}"
unset _floppy_name
