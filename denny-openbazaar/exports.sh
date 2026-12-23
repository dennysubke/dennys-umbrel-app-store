# OpenBazaar binds WebAuthn and the web API to the exact HTTPS origin.
# Avahi may have adjusted the host name to resolve a conflict on the LAN.
_ob_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENBAZAAR_HOST="${_ob_host:-${DEVICE_DOMAIN_NAME}}"
unset _ob_host

# The vault protects node state independently of the user's wallet passphrase.
export APP_DENNY_OPENBAZAAR_VAULT="$(derive_entropy "app-${EXPORTS_APP_ID}-vault-passphrase")"
