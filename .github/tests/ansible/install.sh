#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "ansible check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-ansible
fixture="$RUNNER_TEMP/ansible"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ansible-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec ansible-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18622([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ansible/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ansible'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec ansible-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18622' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ansible-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
setup=${app}_setup_1
editor() { host docker exec -w /home/coder/Ansible "$web" "$@"; }
ready() {
  local container image
  for container in "$web" "$setup"; do
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      .Config.User == "1000:1000" and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$setup" | jq -e '.[0] |
    .State.Status == "exited" and .State.ExitCode == 0 and
    all(.Mounts[]; .Destination != "/home/coder")' >/dev/null
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web") == healthy ]]; then
      editor test ! -w /runtime
      editor test -w /home/coder/Ansible
      return 0
    fi
    sleep 2
  done
  return 1
}
ready
app_password=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app) | .credentials.defaultPassword | select(length >= 16)')
echo "::add-mask::$app_password"
test "$app_password" != "$password"
test "$(editor stat -c %a /home/coder/.ssh)" = 700
editor ssh -V
editor git --version
editor python3 -c 'from importlib.metadata import version; assert version("ansible") == "15.1.0" and version("ansible-core") == "2.22.1"'
editor ansible-inventory --graph
editor ansible-config dump | grep -E '^HOST_KEY_CHECKING.*True'
editor ansible-playbook site.yml --syntax-check
editor ansible-playbook site.yml --check --diff | tee "$fixture/diff"
grep -q 'Nextcloud' "$fixture/diff"
editor test ! -e SERVICES.md
editor ansible-playbook site.yml | tee "$fixture/first"
grep -q 'changed=1' "$fixture/first"
editor grep -q 'photos.home.arpa' SERVICES.md
editor ansible-playbook site.yml | tee "$fixture/second"
grep -q 'changed=0' "$fixture/second"
echo 'Verified check mode, rendered file and idempotence'

# A single disposable SSH target on this app's bridge. Pass only the public key
# to the target, then obtain its host key directly via Docker before connecting.
editor ssh-keygen -q -t ed25519 -N '' -f /home/coder/.ssh/lab
host docker run -d --name ansible-lab --network "${app}_editor" \
  -e PUID=1000 -e PGID=1000 -e USER_NAME=labrunner -e SUDO_ACCESS=false \
  -e PASSWORD_ACCESS=false -e PUBLIC_KEY="$(editor cat /home/coder/.ssh/lab.pub)" \
  linuxserver/openssh-server@sha256:8cdd15198d23b44b2d5f2c229927f02f02a4cdce2e11cb430d0ef406160fb210
editor python3 -c '
import socket, time
for _ in range(40):
    try:
        with socket.create_connection(("ansible-lab", 2222), timeout=3) as sock:
            if sock.recv(32).startswith(b"SSH-"):
                break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit("SSH test host did not start")
'
host_key=$(host docker exec ansible-lab cat /config/ssh_host_keys/ssh_host_ed25519_key.pub)
[[ $host_key == ssh-ed25519* ]]
editor sh -c 'printf "[ansible-lab]:2222 %s\n" "$1" > ~/.ssh/known_hosts' sh "$host_key"
editor ansible -i 'ansible-lab,' all -u labrunner --private-key /home/coder/.ssh/lab \
  -e ansible_port=2222 -e '{"ansible_ssh_common_args":"-o StrictHostKeyChecking=yes -o BatchMode=yes"}' \
  -m ansible.builtin.raw -a 'id -un' | tee "$fixture/ssh"
grep -q 'labrunner' "$fixture/ssh"
host docker rm -fv ansible-lab
echo "Verified Ansible over SSH with strict host key checking on $arch"

editor rm SERVICES.md
printf '%s\n%s\n' "$password" "$app_password" | python3 -u .github/tests/ansible/browser.py "$domain"

editor sed -i 's/photos.home.arpa/archive.home.arpa/' inventory.yml
editor sh -c 'echo retained > ~/.ssh/check.txt'
version=$(editor stat -c '%i-%Y' /runtime/ready)
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready
test "$version" = "$(editor stat -c '%i-%Y' /runtime/ready)"
editor grep -q retained /home/coder/.ssh/check.txt
editor grep -q 'archive.home.arpa' inventory.yml
editor grep -q 'photos.home.arpa' SERVICES.md
editor ansible-playbook site.yml --check --diff | tee "$fixture/edited"
grep -q 'archive.home.arpa' "$fixture/edited"
editor grep -q 'photos.home.arpa' SERVICES.md
echo "Verified Ansible and a cached restart with persistent data on $arch"
