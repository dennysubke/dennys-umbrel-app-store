#!/usr/bin/env bash
set -euo pipefail

case $(uname -m) in
  x86_64) arch=amd64; checksum=8ec42f70f5db7bfe584790b06af3f7e2b16f48488ea4c96e0ebd8cea40990dfa ;;
  aarch64) arch=arm64; checksum=27c89f905e06aa1706bddb3c55d53dbbc550df8a44043cd77b36bc7ea66e156b ;;
  *) exit 1 ;;
esac
release=RELEASE.2025-03-12T18-04-18Z
work=$(mktemp -d)
curl -fsSL --retry 3 "https://github.com/minio/minio/releases/download/$release/minio.linux-$arch.$release" -o "$work/minio"
printf '%s  %s\n' "$checksum" "$work/minio" | sha256sum --check
chmod +x "$work/minio"
image=$(yq -r '.services.minio.image' denny-ente-photos/docker-compose.yml)
container=ente-storage-upgrade
volume=$(docker volume create)
trap 'docker rm -f "$container" >/dev/null 2>&1 || true; docker volume rm "$volume" >/dev/null' EXIT
storage() {
  docker run -d --name "$container" -v "$volume:/data" \
    -e MINIO_ROOT_USER=fixture -e MINIO_ROOT_PASSWORD=disposable-storage-password \
    "$@" "$image" server /data >/dev/null
  for attempt in {1..60}; do
    if docker exec "$container" mcli alias set fixture http://127.0.0.1:9000 fixture disposable-storage-password >/dev/null 2>&1; then return; fi
    sleep 1
  done
  docker logs "$container"
  return 1
}

# Both stages use the same volume. The first runs the exact server binary shipped by the old package.
storage -v "$work/minio:/legacy-minio:ro" --entrypoint /legacy-minio
head -c 65536 /dev/urandom > "$work/object"
for bucket in b2-eu-cen wasabi-eu-central-2-v3 scw-eu-fr-v3; do
  docker exec "$container" mcli mb "fixture/$bucket"
  docker exec -i "$container" mcli pipe "fixture/$bucket/existing" < "$work/object"
done
docker stop "$container" >/dev/null
docker rm "$container" >/dev/null
storage
for bucket in b2-eu-cen wasabi-eu-central-2-v3 scw-eu-fr-v3; do
  docker exec "$container" mcli cat "fixture/$bucket/existing" | cmp - "$work/object"
done
