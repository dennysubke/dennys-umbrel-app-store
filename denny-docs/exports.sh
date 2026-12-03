# The mDNS name matches the certificate Umbrel presents, including collision suffixes.
_docs_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DOCS_HOST="${_docs_host:-${DEVICE_DOMAIN_NAME}}"
unset _docs_host
export APP_DENNY_DOCS_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_DOCS_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-docs-db")"
export APP_DENNY_DOCS_HUB_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-yhub-db")"
export APP_DENNY_DOCS_ID_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-keycloak-db")"
export APP_DENNY_DOCS_S3="$(derive_entropy "app-${EXPORTS_APP_ID}-objects" | cut -c1-40)"
export APP_DENNY_DOCS_OIDC="$(derive_entropy "app-${EXPORTS_APP_ID}-oidc")"
export APP_DENNY_DOCS_DJANGO="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"
export APP_DENNY_DOCS_PROVIDER="$(derive_entropy "app-${EXPORTS_APP_ID}-converter")"
