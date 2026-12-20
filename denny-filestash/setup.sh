#!/bin/sh
set -eu
umask 077
mkdir -p /state/config
config=/state/config/config.json
if [ -e "$config" ]; then
  # The admin panel owns this file after installation.
  test -s "$config"
  exit 0
fi

entry=$(printf '%s\n' "${INITIAL_PASSWORD:?}" | htpasswd -niBC 12 admin)
hash=${entry#admin:}
test "${#hash}" -eq 60
tmp=$(mktemp /state/config/.initial.XXXXXX)
trap 'rm -f "$tmp"' EXIT
# The local login uses the admin password and a fixed server-side directory.
# Filestash creates its own secret key and encrypts the mappings on startup.
cat > "$tmp" <<EOF
{
  "auth": {"admin": "$hash"},
  "general": {"upload_button": true},
  "features": {
    "share": {"default_access": "viewer"},
    "protection": {"enable_chromecast": false}
  },
  "connections": [
    {"type": "sftp", "label": "SFTP"},
    {"type": "samba", "label": "SMB"},
    {"type": "local", "label": "Umbrel"},
    {"type": "webdav", "label": "WebDAV"},
    {"type": "s3", "label": "S3"}
  ],
  "middleware": {
    "identity_provider": {
      "type": "passthrough",
      "params": "{\"strategy\":\"password_only\"}"
    },
    "attribute_mapping": {
      "related_backend": "Umbrel",
      "params": "{\"Umbrel\":{\"type\":\"local\",\"password\":\"{{ .password }}\",\"path\":\"/files/\"}}"
    }
  }
}
EOF
mv "$tmp" "$config"
