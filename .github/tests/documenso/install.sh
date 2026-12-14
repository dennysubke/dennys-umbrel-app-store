#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Documenso test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-documenso
web=${app}_web_1
host() { docker exec documenso-host "$@"; }
umbrel() { timeout --kill-after=5s 720 docker exec documenso-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])8868([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-documenso/*' | grep -v 'sha256:'; then
    echo 'Another package references port 8868' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Documenso'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec documenso-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/app.json"
jq -e '.requiresHttps and .port == 8868' "$fixture/app.json" >/dev/null
initial=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/app.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n documenso-test -i "$fixture/ca.crt"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"

printf '%s' "$password" >"$fixture/owner"
printf '%s' "$initial" >"$fixture/initial"
openssl rand -hex 21 | tr -d '\n' >"$fixture/changed"
for phase in install restart settings; do
    echo "Checking $phase on $(uname -m)"
    ready=false
    for _ in {1..100}; do
        if host docker inspect "$web" 2>/dev/null | jq -e --arg phase "$phase" '.[0] |
            .State.Health.Status=="healthy" and
            ($phase!="settings" or any(.Config.Env[]; .=="NEXT_PRIVATE_SMTP_FROM_NAME=Example Office"))' >/dev/null; then
            ready=true
            break
        fi
        sleep 2
    done
    [[ $ready == true ]]
    for component in web db; do
        host docker inspect "${app}_${component}_1" | jq -e '.[0] |
           (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length)==0 and
           all(.Mounts[]; .Destination!="/var/run/docker.sock") and
           (.NetworkSettings.Networks | keys | all(startswith("denny-documenso_")))' >/dev/null
    done
    host docker inspect "$web" | jq -e '.[0] |
        .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and
        .HostConfig.CapDrop==["ALL"]' >/dev/null
    host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
    [[ $(host docker exec "$web" uname -m) == "$(uname -m)" ]]
    host docker exec "${app}_db_1" psql -U postgres -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='documenso'" | grep -qx f
    host docker exec "$web" sh -ec '
      test "$(stat -c %a /var/lib/documenso/cert.p12)" = 600
      openssl pkcs12 -in /var/lib/documenso/cert.p12 -passin env:NEXT_PRIVATE_SIGNING_PASSPHRASE -noout'
    host docker exec "$web" node -e '
      const cached = JSON.parse(require("fs").readFileSync(".documenso-license.json", "utf8"))
      if (!cached.lastChecked) process.exit(1)'
    checksum=$(host docker exec "$web" sha256sum /var/lib/documenso/cert.p12)
    if [[ $phase == install ]]; then
        original=$checksum
    else
        [[ $checksum == "$original" ]]
    fi
    python3 .github/tests/documenso/browser.py "$domain" "$phase" "$fixture"
    if [[ $phase == install ]]; then
        LC_ALL=C pdfsig -nocert "$fixture/signed.pdf" > "$fixture/check"
        grep -F 'Signature is Valid' "$fixture/check"
        grep -F 'Total document signed' "$fixture/check"
        grep -F 'Documenso Local Signing' "$fixture/check"
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    elif [[ $phase == restart ]]; then
        umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"NEXT_PRIVATE_SMTP_FROM_NAME","value":"Example Office"}]' >/dev/null
    fi
done
echo "Verified Documenso on $(uname -m)"
