#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-pinepods
export PINEPODS_TEST_STATE="$RUNNER_TEMP/pinepods"
fixture="$PINEPODS_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec pinepods-host "$@"; }
umbrel() { host umbreld client "$@"; }
docker run -d --name pinepods-host --hostname umbrel --privileged --network host --cgroupns host \
  --tmpfs /run --tmpfs /run/lock -v /sys/fs/cgroup:/sys/fs/cgroup:rw \
  -v /home/umbrel/umbrel -v /var/lib/docker -v /var/lib/containerd \
  ghcr.io/getumbrel/umbrelos:2.0.1@sha256:beced44fb3b31f44330785619d93b7ee34ceb6c8e638e765375f1d3ab406a299 /sbin/init
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name PinePods --password disposable-pinepods-umbrel >/dev/null

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install PinePods'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8040 and .requiresHttps) | .credentials | select(.defaultUsername == "admin" and (.defaultPassword | length > 16))' > "$PINEPODS_TEST_STATE/credentials.json"
echo "::add-mask::$(jq -r .defaultPassword "$PINEPODS_TEST_STATE/credentials.json")"

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export PINEPODS_TEST_ORIGIN="https://$domain:8040"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$PINEPODS_TEST_STATE/ca.crt"
media=/home/umbrel/umbrel/home/Downloads/PinePods/Fieldnotes
host test -d "${media%/*}"
host mkdir "$media"
# Write the deterministic audio fixture through Umbrel Files' host path.
python3 - "$PINEPODS_TEST_STATE/fixture.wav" <<'PY'
import math, struct, sys, wave
with wave.open(sys.argv[1], "wb") as clip:
    clip.setparams((1, 2, 8000, 0, "NONE", ""))
    clip.writeframes(b"".join(struct.pack("<h", round(4096 * math.sin(i * 2 * math.pi * 440 / 8000))) for i in range(16000)))
PY
docker exec -i pinepods-host tee "$media/fixture.wav" < "$PINEPODS_TEST_STATE/fixture.wav" >/dev/null
host chmod 755 "$media"
host chmod 644 "$media/fixture.wav"
host docker inspect denny-pinepods_web_1 | jq -e '.[0].Mounts | any(.Destination == "/opt/pinepods/local-media/library" and (.RW == false))' >/dev/null
python3 .github/tests/pinepods/player.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
python3 .github/tests/pinepods/player.py verify
