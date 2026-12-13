#!/usr/bin/env bash
# The privileged systemd host is a disposable CI VM fixture. The app drops all capabilities.
set -euo pipefail
umask 077
app=denny-tutabridge
container=denny-tutabridge_web_1
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
host() { timeout --kill-after=5s 240 docker exec tb-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }
cleanup() {
    result=$?
    if (( result != 0 )); then
        timeout 10 docker exec tb-host docker ps -a --format '{{.Names}} {{.Status}}' || true
        timeout 10 docker exec tb-host docker logs --tail 30 "$container" 2>&1 |
            grep -Ei 'integrity check failed|access denied|Permission denied|read-only file system|not found|fatal: unable to access|exec format error|volume|certificate|unable to resolve' || true
    fi
    docker rm -f tb-host >/dev/null 2>&1 || true
    rm -rf "$fixture"
}
trap cleanup EXIT
trap 'echo "Verification failed at line $LINENO" >&2' ERR

ref=$(awk '$1 == "image:" {print $2}' "$app/docker-compose.yml")
[[ $ref =~ ^ghcr.io/dennysubke/tutabridge-web:.*@sha256:[0-9a-f]{64}$ ]]
docker buildx imagetools inspect --raw "${ref%%:*}@${ref#*@}" | jq -e '[.manifests[].platform | select(.os=="linux") | .architecture] | unique == ["amd64","arm64"]' >/dev/null
docker run -d --name tb-host --hostname umbrel --privileged --network host --cgroupns host \
  --tmpfs /run --tmpfs /run/lock -v /sys/fs/cgroup:/sys/fs/cgroup:rw \
  -v /home/umbrel/umbrel -v /var/lib/docker -v /var/lib/containerd \
  ghcr.io/getumbrel/umbrelos:2.0.1@sha256:beced44fb3b31f44330785619d93b7ee34ceb6c8e638e765375f1d3ab406a299 /sbin/init
mkdir -p "$repo"
cp -r "$app" "$repo/"
printf 'id: "denny"\nname: "Bridge tests"\n' >"$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test a disposable package'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
echo "Wait for the Umbrel API"
for i in {1..60}; do
    if [[ -s $fixture/url ]] && timeout --kill-after=2s 10 docker exec tb-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
echo "Create a disposable owner"
umbrel user.register.mutate --name Owner --password "$(openssl rand -hex 18)" >/dev/null
echo "Add the community store"
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
echo "Install the pinned package"
if ! umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    # Umbrel can fail while pulling its own legacy services before starting the app.
    if grep -Fq 'legacy-compat/docker-compose.yml up' "$fixture/install.log"; then
        echo 'Retry the legacy service download on the disposable host'
        host docker compose --project-name umbrel --file /opt/umbreld/source/modules/apps/legacy-compat/docker-compose.yml pull
        umbrel apps.install.mutate --appId "$app" >/dev/null
    else
        grep 'TRPCClientError: ' "$fixture/install.log" | cut -c 1-180 | head -1
        exit 1
    fi
fi
umbrel apps.details.query --appId "$app" >"$fixture/details.json"
jq -e '.requiresHttps and .port==8986 and (.credentials.password|length>=12)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin=https://$domain:8986
request() { curl --fail --silent --show-error --max-time 10 --resolve "$domain:8986:127.0.0.1" --cacert "$fixture/ca.crt" -H "Origin: $origin" "$@"; }
for round in install restart;do
    for i in {1..80}; do
        if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null;then break;fi
        sleep 2
    done
    host docker inspect "$container" | jq -e '.[0] | .State.Health.Status=="healthy" and .Config.User=="1000:1000" and (.HostConfig.Privileged|not) and .HostConfig.ReadonlyRootfs and any(.HostConfig.CapDrop[]; ascii_upcase=="ALL" or ascii_upcase=="CAP_ALL") and (.HostConfig.PortBindings|keys==["1025/tcp","1143/tcp"]) and any(.Mounts[]; .Destination=="/data" and .RW)' >/dev/null
    echo "Verify health, architecture and web access after $round"
    web /usr/local/lib/tutabridge/web-health.sh
    test "$(web uname -m)" = "$(uname -m)"
    request "$origin/" > "$fixture/home.html"
    grep -q TutaBridge "$fixture/home.html"
    script=$(grep -oE '/assets/web-[A-Za-z0-9_-]+[.]js' "$fixture/home.html" | head -1)
    request "$origin$script" >"$fixture/web.js"
    test "$(wc -c <"$fixture/web.js")" -gt 100000
    for target in status events download certificate;do
        code=$(curl -sS --max-time 10 --resolve "$domain:8986:127.0.0.1" --cacert "$fixture/ca.crt" -o /dev/null -w '%{http_code}' "$origin/api/$target")
        test "$code" = 401
    done
    jq -c '{password:.credentials.password}' "$fixture/details.json" | request -c "$fixture/cookies" -H 'Content-Type: application/json' --data-binary @- "$origin/api/login"
    request -b "$fixture/cookies" "$origin/api/status" | jq -e --arg host "$domain" '.phase=="setup" and .host==$host and .imap_port==19993 and .smtp_port==19465' >/dev/null
    request -b "$fixture/cookies" "$origin/api/certificate" >"$fixture/mail-$round.crt"
    openssl x509 -in "$fixture/mail-$round.crt" -noout
    web cat /data/config/tutabridge/cert.pem >"$fixture/leaf.crt"
    openssl verify -verify_hostname "$domain" -purpose sslserver -CAfile "$fixture/mail-$round.crt" "$fixture/leaf.crt"
    web test "$(web stat -c %a /data/config/tutabridge/key.pem)" = 600
    if [[ $round == install ]];then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    fi
done
cmp "$fixture/mail-install.crt" "$fixture/mail-restart.crt"
echo 'Verified Umbrel HTTPS, admin login, setup, ports, identity and restart'
