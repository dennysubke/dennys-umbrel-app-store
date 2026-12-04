#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-plmail
export PLMAIL_TEST_STATE="$RUNNER_TEMP/plmail"
state=$PLMAIL_TEST_STATE
repo="$state/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec plmail-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec denny-plmail_web_1 "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name plMail --password disposable-plmail-umbrel >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install plMail'
npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$state/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$state/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$state/details"
jq -e '.requiresHttps and .port == 30519 and .credentials.username == "admin@plmail.local"' "$state/details" >/dev/null
jq -er '.credentials.password | select(length >= 16)' "$state/details" > "$state/login-password"
printf '::add-mask::%s\n' "$(cat "$state/login-password")"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export PLMAIL_ORIGIN="https://$domain:30519"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/umbrel-ca.crt"

ready() {
  for attempt in {1..100}; do
    if curl --noproxy '*' -fsS --cacert "$state/umbrel-ca.crt" --max-time 5 "$PLMAIL_ORIGIN/healthz" 2>/dev/null |
        jq -e '.status == "ok" and .checks.database' >/dev/null; then
      [[ $(web printenv APP_PUBLIC_URL) == "$PLMAIL_ORIGIN" ]]
      return
    fi
    sleep 2
  done
  return 1
}
ready
[[ $(curl --noproxy '*' --cacert "$state/umbrel-ca.crt" -sS -o /dev/null -w '%{http_code}' "$PLMAIL_ORIGIN/install") == 404 ]]
web sha256sum /app/var/data/secrets/generated.env /app/var/data/secrets/jwt/private.pem > "$state/keys-before"

# A mailbox and test CA that exist only on this disposable machine.
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj '/CN=mail.plmail.test' \
  -addext 'subjectAltName=DNS:mail.plmail.test,IP:127.0.0.1' -keyout "$state/mail.key" -out "$state/mail-ca.crt" 2>/dev/null
openssl pkcs12 -export -in "$state/mail-ca.crt" -inkey "$state/mail.key" -out "$state/mail.p12" -name greenmail -passout pass:changeit
keystore=/home/umbrel/umbrel/plmail-test-mail.p12
docker exec -i plmail-host sh -ec 'cat > "$1" && chmod 0644 "$1"' sh "$keystore" < "$state/mail.p12"
network=$(host docker inspect denny-plmail_db_1 --format '{{range $name, $_ := .NetworkSettings.Networks}}{{$name}}{{end}}')
host docker run -d --name plmail-test-mail --network "$network" --network-alias mail.plmail.test \
  -p 127.0.0.1::3465 -p 127.0.0.1::3993 -v "$keystore:/home/greenmail/greenmail.p12:ro" \
  -e 'GREENMAIL_OPTS=-Dgreenmail.setup.test.all -Dgreenmail.hostname=0.0.0.0 -Dgreenmail.tls.keystore.file=/home/greenmail/greenmail.p12 -Dgreenmail.tls.keystore.password=changeit -Dgreenmail.users=reader:fixture-pass@plmail.test -Dgreenmail.users.login=email' \
  greenmail/standalone:2.1.16@sha256:6922187fce3d4947e558f13e19f0902344506361f45aa765f952d42c0b508a3a >/dev/null
host docker port plmail-test-mail 3465/tcp | cut -d: -f2 > "$state/smtp-port"
host docker port plmail-test-mail 3993/tcp | cut -d: -f2 > "$state/imap-port"
trust_test_mail() {
  docker exec -i plmail-host docker exec -i denny-plmail_web_1 sh -ec \
    'cat > /usr/local/share/ca-certificates/plmail-test.crt && update-ca-certificates >/dev/null' < "$state/mail-ca.crt"
}
trust_test_mail
python3 .github/tests/plmail/mail.py send

# Leave the fixture alive across the app restart without holding its network open.
host docker network disconnect "$network" plmail-test-mail
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
host docker network connect --alias mail.plmail.test "$network" plmail-test-mail
ready
trust_test_mail
web sha256sum /app/var/data/secrets/generated.env /app/var/data/secrets/jwt/private.pem > "$state/keys-after"
cmp "$state/keys-before" "$state/keys-after"
python3 .github/tests/plmail/mail.py reopen
