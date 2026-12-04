#!/usr/bin/env bash
set -euo pipefail
app=denny-peertube
state="$RUNNER_TEMP/peertube"
umask 077
mkdir -p "$state"
host() { docker exec peertube-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == restart ]]; then
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
  exit
fi
docker run -d --name peertube-host --hostname umbrel --privileged --network host --cgroupns host \
  --tmpfs /run --tmpfs /run/lock -v /sys/fs/cgroup:/sys/fs/cgroup:rw \
  -v /home/umbrel/umbrel -v /var/lib/docker -v /var/lib/containerd \
  ghcr.io/getumbrel/umbrelos:2.0.1@sha256:beced44fb3b31f44330785619d93b7ee34ceb6c8e638e765375f1d3ab406a299 /sbin/init
for ((i=0;i<100;i++)); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name PeerTube --password disposable-umbrel-ci-account >/dev/null

fixture="$state/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install PeerTube'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for ((i=0;i<30;i++)); do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8871 and .requiresHttps) | .credentials' > "$state/credentials.json"
password=$(jq -er .defaultPassword "$state/credentials.json")
echo "::add-mask::$password"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[a-zA-Z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
printf 'https://%s:8871\n' "$domain" > "$state/origin"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
# Umbrel rewrites legacy paths containing /data/storage. Check the installed bind.
host docker inspect denny-peertube_web_1 | jq -e '.[0].Mounts | map({key: .Destination, value: .Source}) | from_entries |
  .["/data"] == ((.["/config"] | rtrimstr("/config")) + "/media")' >/dev/null
host docker exec denny-peertube_web_1 test -w /data
host docker exec denny-peertube_web_1 ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=480x270:rate=25 \
  -f lavfi -i sine=frequency=440:sample_rate=44100 -t 3 -c:v libx264 -pix_fmt yuv420p -g 25 -c:a aac -movflags +faststart /tmp/umbrel-test.mp4
host docker exec denny-peertube_web_1 cat /tmp/umbrel-test.mp4 > "$state/test.mp4"
