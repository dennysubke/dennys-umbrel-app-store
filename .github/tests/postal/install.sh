#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-postal
fixture="$RUNNER_TEMP/postal-ci"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec postal-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Postal --password disposable-postal-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Postal'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8957 and .credentials.username == "admin@postal.local" and (.credentials.password | length > 0)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8957"
ca="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
request() { curl --noproxy "*" --cacert "$ca" --max-time 30 -sS "$@"; }
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export POSTAL_TEST_DIR="$fixture" POSTAL_TEST_HOST="$domain"
web() { host docker exec denny-postal_web_1 "$@"; }
ready() {
  local name attempt
  for name in db web worker smtp; do
    for attempt in {1..60}; do
      [[ "$(host docker inspect -f '{{.State.Health.Status}}' "denny-postal_${name}_1")" == healthy ]] && break
      sleep 3
    done
    host docker inspect "denny-postal_${name}_1" | jq -e '.[0] |
      .State.Health.Status == "healthy" and .HostConfig.Privileged == false and
      (.NetworkSettings.Networks | keys | all(startswith("denny-postal_"))) and
      ((.HostConfig.PortBindings // {} | keys) == (if .Name == "/denny-postal_smtp_1" then ["12525/tcp"] else [] end))' >/dev/null
  done
  [[ "$(web uname -m)" == "$(uname -m)" ]]
  [[ "$(web id -u)" == 1000 ]]
  request -f "$origin/login" -o "$fixture/login.html"
  grep -q 'Welcome to Postal' "$fixture/login.html"
}
ready
web cat /config/local.cert > "$fixture/local.cert"
keys=$(web sha256sum /config/signing.key /config/local.key /config/local.cert)
# Only the disposable test database contains this reserved domain. Development
# mode holds both messages without an external delivery attempt.
web bundle exec ruby -r./config/environment -e '
  raise unless User.count == 1 && User.first.admin? && Postal.version == "3.5.0"
  org = Organization.create!(name: "Mail test", owner: User.first)
  server = org.servers.create!(name: "Sandbox", mode: "Development")
  server.domains.create!(name: "sender.example", verification_method: "DNS", verified_at: Time.now.utc)
  keys = %w[API SMTP].map { |type| server.credentials.create!(name: type, type: type).key }
  puts JSON.generate(keys)
' > "$fixture/keys.json"
python3 .github/tests/postal/mail.py install
web bundle exec ruby -r./config/environment -e '
  server = Server.first
  60.times do
    break if server.reload.message_db.messages(where: {held: true}, count: true) == 2
    sleep 1
  end
  raise unless Server.first.held_messages == 2 && QueuedMessage.count.zero?
  User.first.update!(password: "Changed-Postal-test-8957!")
'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ "$(web sha256sum /config/signing.key /config/local.key /config/local.cert)" == "$keys" ]]
web bundle exec ruby -r./config/environment -e '
  raise unless User.count == 1 && Server.first.held_messages == 2 && Credential.count == 2
'
python3 .github/tests/postal/mail.py restart
