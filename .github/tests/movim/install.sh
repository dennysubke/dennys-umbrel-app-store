#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-movim
web=denny-movim_web_1
state="$RUNNER_TEMP/movim"
fixture="$state/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec movim-host "$@"; }
inner() { host docker "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Movim --password disposable-movim-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Movim'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 4592 and .requiresHttps)' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export MOVIM_ORIGIN="https://$domain:4592"
[[ $(inner exec "$web" printenv DAEMON_URL) == "$MOVIM_ORIGIN/" ]]
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/umbrel.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n movim-umbrel-ci -i "$state/umbrel.crt"

# Provide a private XMPP service with its own accounts and TLS chain to the test clients.
xmpp=xmpp.movim.test
image=prosodyim/prosody:13.0@sha256:a16187c6d836237a507184985c902cd4e58267390df23ebd6d111b0c30916d01
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj '/CN=Movim CI CA' \
  -addext 'basicConstraints=critical,CA:TRUE' -keyout "$state/ca.key" -out "$state/ca.crt" 2>/dev/null
openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$xmpp" -keyout "$state/server.key" -out "$state/server.csr" 2>/dev/null
printf 'subjectAltName=DNS:%s\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n' "$xmpp" > "$state/leaf.ext"
openssl x509 -req -in "$state/server.csr" -CA "$state/ca.crt" -CAkey "$state/ca.key" -CAcreateserial \
  -days 2 -extfile "$state/leaf.ext" -out "$state/server.crt"
# Systemd mounts a private /tmp inside the nested host. Its app-data volume is shared with Docker.
certs=/home/umbrel/umbrel/movim-ci-certs
host install -d -m 755 "$certs"
for pair in "server.crt:$xmpp.crt" "server.key:$xmpp.key" "ca.crt:ci-ca.pem"; do
  docker exec -i movim-host sh -c 'umask 077; cat > "$1"' sh "$certs/${pair#*:}" < "$state/${pair%%:*}"
done
host chgrp -R "$(inner run --rm --entrypoint id "$image" -g prosody)" "$certs"
host chmod 640 "$certs/$xmpp.crt" "$certs/$xmpp.key"
host chmod 644 "$certs/ci-ca.pem"
inner network create movim-ci
inner run -d --name movim-xmpp --hostname "$xmpp" --network movim-ci --network-alias "$xmpp" \
  -e "PROSODY_VIRTUAL_HOSTS=$xmpp" -v "$certs:/etc/prosody/certs:ro" "$image"
for name in robin sam; do inner exec movim-xmpp prosodyctl register "$name" "$xmpp" "disposable-$name-ci"; done

connect_and_wait() {
  inner network connect movim-ci "$web"
  inner cp "$certs/ci-ca.pem" "$web:/usr/local/share/ca-certificates/movim-ci.crt"
  inner exec "$web" update-ca-certificates >/dev/null
  for attempt in {1..90}; do
    if curl --noproxy '*' -fsS --cacert "$state/umbrel.crt" --max-time 5 "$MOVIM_ORIGIN/login" \
        -o "$state/login.html" 2>/dev/null && grep -q 'name="username"' "$state/login.html"; then return 0; fi
    sleep 2
  done
  return 1
}

connect_and_wait
# Separate fresh visitors must receive separate session cookies.
cookie() {
  curl --noproxy '*' -fsS --cacert "$state/umbrel.crt" -c - -o /dev/null "$MOVIM_ORIGIN/login" |
    awk '$6 == "MOVIM_SESSION_ID" { print $7 }'
}
first=$(cookie)
second=$(cookie)
[[ ${#first} == 32 && ${#second} == 32 && "$first" != "$second" ]]
python3 .github/tests/movim/chat.py send
inner exec --user www-data "$web" php daemon.php setAdmin "robin@$xmpp"
before=$(inner exec "$web" sha256sum /var/www/movim/cache/vapid_keys.json)
# The extra network belongs to the test fixture and is restored on the new container.
inner network disconnect movim-ci "$web"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
connect_and_wait
python3 .github/tests/movim/chat.py reopen
after=$(inner exec "$web" sha256sum /var/www/movim/cache/vapid_keys.json)
[[ $before == "$after" ]]
[[ $(inner exec denny-movim_db_1 psql -U movim -Atc "SELECT admin FROM users WHERE id='robin@$xmpp'") == t ]]
