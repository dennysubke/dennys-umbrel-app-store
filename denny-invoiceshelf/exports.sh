# Use the mDNS name in the Umbrel LAN certificate, including any collision suffix.
_invoiceshelf_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_INVOICESHELF_HOST="${_invoiceshelf_host:-${DEVICE_DOMAIN_NAME}}"
unset _invoiceshelf_host
