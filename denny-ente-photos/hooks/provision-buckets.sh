#!/bin/sh
set -eu

until mcli alias set ente http://minio:3200 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null; do
  sleep 2
done

for bucket in b2-eu-cen wasabi-eu-central-2-v3 scw-eu-fr-v3; do
  mcli mb --ignore-existing "ente/$bucket"
done
