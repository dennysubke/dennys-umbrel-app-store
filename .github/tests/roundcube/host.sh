#!/usr/bin/env bash
set -euo pipefail

app=denny-roundcube
state="$RUNNER_TEMP/roundcube"
mkdir -p "$state"
host() { docker exec roundcube-host "$@"; }
umbrel() { host umbreld client "$@"; }

case "$1" in
  install)
    for attempt in $(seq 1 90); do
      if umbrel user.exists.query >/dev/null 2>&1; then break; fi
      sleep 3
    done
    umbrel user.register.mutate --name Roundcube --password disposable-roundcube-host >/dev/null
    fixture="$state/store"
    repo="$fixture/repositories/umbrel-apps.git"
    mkdir -p "$repo"
    cp -r "$app" umbrel-app-store.yml "$repo/"
    git -C "$repo" init -q --initial-branch=main
    git -C "$repo" add .
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Roundcube'
    npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
    node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
    server_pid=$!
    trap 'kill "$server_pid" 2>/dev/null || true' EXIT
    for attempt in $(seq 1 30); do
      [[ -s "$fixture/url" ]] && break
      sleep 1
    done
    umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
    umbrel apps.install.mutate --appId "$app"
    umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 8741 and .requiresHttps)' >/dev/null
    domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
    [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
    printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
    printf 'https://%s:8741\n' "$domain" > "$state/origin"
    umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/umbrel-ca.crt"
    ;;
  configure)
    # This mailbox only exists on the disposable Umbrel network.
    openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj '/CN=roundcube-test-mail' \
      -addext 'subjectAltName=DNS:roundcube-test-mail' -keyout "$state/mail.key" -out "$state/mail-ca.pem" 2>/dev/null
    openssl pkcs12 -export -in "$state/mail-ca.pem" -inkey "$state/mail.key" \
      -out "$state/mail.p12" -name greenmail -passout pass:changeit
    keystore=/home/umbrel/umbrel/roundcube-test-mail.p12
    docker exec -i roundcube-host sh -ec 'cat > "$1" && chmod 0644 "$1"' sh "$keystore" < "$state/mail.p12"
    host docker run -d --name roundcube-test-mail --network umbrel_main_network \
      -v "$keystore:/home/greenmail/greenmail.p12:ro" \
      -e 'GREENMAIL_OPTS=-Dgreenmail.setup.test.all -Dgreenmail.hostname=0.0.0.0 -Dgreenmail.tls.keystore.file=/home/greenmail/greenmail.p12 -Dgreenmail.tls.keystore.password=changeit -Dgreenmail.users=reader:fixture-pass@roundcube.test -Dgreenmail.users.login=email' \
      greenmail/standalone:2.1.16@sha256:6922187fce3d4947e558f13e19f0902344506361f45aa765f952d42c0b508a3a >/dev/null
    trust=$(host docker inspect denny-roundcube_web_1 --format '{{range .Mounts}}{{if eq .Destination "/var/roundcube/trust"}}{{.Source}}{{end}}{{end}}')
    test -n "$trust"
    docker exec -i roundcube-host sh -ec 'cat > "$1/mail-ca.pem"' sh "$trust" < "$state/mail-ca.pem"
    umbrel apps.setSettings.mutate --appId "$app" --environment '[
      {"name":"IMAP_SERVER","value":"ssl://roundcube-test-mail:3993"},
      {"name":"SMTP_SERVER","value":"tls://roundcube-test-mail:3025"}
    ]' >/dev/null
    ;;
  restart)
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ;;
  *) exit 2 ;;
esac

for attempt in $(seq 1 90); do
  if curl -fsS --noproxy '*' --max-time 8 --cacert "$state/umbrel-ca.crt" "$(cat "$state/origin")" > "$state/login.html" 2>/dev/null; then
    if [[ $1 == install ]]; then marker='Connect your mailbox'; else marker='id="rcmloginuser"'; fi
    if grep -Fq "$marker" "$state/login.html"; then exit 0; fi
  fi
  sleep 3
done
echo 'The expected Roundcube page did not appear over the Umbrel HTTPS gateway.' >&2
exit 1
