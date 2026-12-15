#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "dpad check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-dpad
container=${app}_web_1
fixture="$RUNNER_TEMP/dpad"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec dpad-host "$@"; }
umbrel() { timeout --kill-after=5s 840 docker exec dpad-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18282([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-dpad/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install dpad'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18282' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n dpad-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" "${app}_reader_1" 2>/dev/null |
      jq -e 'length == 2 and all(.[]; .State.Health.Status == "healthy")' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}
ready
for service in web reader; do
  name="${app}_${service}_1"
  host docker inspect "$name" | jq -e '.[0] | .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and .HostConfig.CapDrop == ["ALL"]' >/dev/null
  image=$(host docker inspect "$name" --format '{{.Image}}')
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64) arch=arm64 ;;
    *) exit 1 ;;
  esac
  [[ $(host docker image inspect "$image" --format '{{.Architecture}}') == "$arch" ]]
done
host docker inspect "${app}_reader_1" | jq -e '.[0] | .HostConfig.NetworkMode == "none" and
  any(.Mounts[]; .Destination == "/var/run/docker.sock" and (.RW | not))' >/dev/null
host docker inspect "$container" | jq -e '.[0] | .Config.User == "1000:1000" and
  (.NetworkSettings.Networks | keys == ["denny-dpad_frontend"]) and
  all(.Mounts[]; .Source != "/var/run/docker.sock" and .Source != "/run/docker.sock") and
  any(.Mounts[]; .Destination == "/bridge" and (.RW | not))' >/dev/null
host docker network inspect "${app}_frontend" | jq -e '.[0].Internal' >/dev/null
[[ "$(web /app/dpad --version)" == "dp version v0.42.0" ]]
host docker run -d --name dpad-sample --network none --read-only --cap-drop ALL \
    --label test.hidden=keep-this-hidden --label com.docker.compose.project=example --label com.docker.compose.service=sample \
    -e PRIVATE_VALUE=keep-this-hidden busybox:1.37.0@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec \
    sh -c 'while true; do echo "INFO sample ready"; sleep 3; done' >/dev/null
sample=$(host docker inspect -f '{{.Id}}' dpad-sample)
docker exec -i dpad-host docker run --rm -i --network none --cap-drop ALL --read-only --user 1000:1000 \
  --volumes-from "$container:ro" python:3.14-alpine@sha256:fc403c2c50f4565c87acd31ec1c134cd3bbd7819a35f3018307515d7ed1f6c86 \
  python -IB - "$sample" < .github/tests/dpad/reader.py
for stage in install restart; do
  if [[ $stage == restart ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ready
  fi
  printf '%s' "$password" | python3 .github/tests/dpad/browser.py "$domain"
  [[ $(host docker inspect -f '{{.State.Running}}' dpad-sample) == true ]]
done
echo "Verified dpad on $arch"
