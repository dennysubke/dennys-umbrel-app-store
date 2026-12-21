#!/bin/sh
set -eu
rc alias set local http://objects:9000 freehire-admin "$ADMIN_KEY" >/dev/null
rc bucket create local/freehire --ignore-existing
cat > /tmp/uploads.json <<'POLICY'
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect":"Allow","Action":["s3:GetObject","s3:PutObject","s3:DeleteObject","s3:AbortMultipartUpload"],"Resource":["arn:aws:s3:::freehire/*"]},
    {"Effect":"Allow","Action":["s3:ListBucket"],"Resource":["arn:aws:s3:::freehire"]}
  ]
}
POLICY
rc admin policy create local uploads /tmp/uploads.json
if ! rc admin user info local freehire-app >/dev/null 2>&1; then
    rc admin user add local freehire-app "$APP_KEY" >/dev/null
fi
rc admin policy attach local uploads --user freehire-app
