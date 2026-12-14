# The 2.23.0 release has two official platform images but no combined index.
case "$(uname -m)" in
  x86_64|amd64)
    export APP_DENNY_DOCUMENSO_IMAGE="documenso/documenso-amd64:v2.23.0@sha256:2bed008b4b152d3adeabcc0d94ef2cf908b01aab361837856b232947c218d46f" ;;
  aarch64|arm64)
    export APP_DENNY_DOCUMENSO_IMAGE="documenso/documenso-arm64:v2.23.0@sha256:64d6b5affa735349acbb542f617586fbff4aa92bba5a0f2407f6dc5f5046ec6d" ;;
  *) export APP_DENNY_DOCUMENSO_IMAGE="" ;;
esac

# Use the host named in the LAN certificate, including any mDNS collision suffix.
_documenso_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DOCUMENSO_HOST="${_documenso_fqdn:-${DEVICE_DOMAIN_NAME}}"
unset _documenso_fqdn
export APP_DENNY_DOCUMENSO_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_DOCUMENSO_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"
export APP_DENNY_DOCUMENSO_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-sessions")"
export APP_DENNY_DOCUMENSO_PRIMARY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption-primary")"
export APP_DENNY_DOCUMENSO_SECONDARY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption-secondary")"
export APP_DENNY_DOCUMENSO_P12="$(derive_entropy "app-${EXPORTS_APP_ID}-pkcs12")"
