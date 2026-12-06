#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
release=/mnt/nanoclaw
user_home=/home/nanoclaw
project=$user_home/nanoclaw
state=/var/lib/nanoclaw-appliance
install -d -m 0700 "$state"
revision=$(cat "$release/revision")

if ! test -f "$state/packages-v1"; then
  apt-get -o Acquire::Retries=4 update
  apt-get -o Acquire::Retries=4 install --no-install-recommends -y \
    ca-certificates curl git jq sudo tmux nginx-light docker.io docker-cli docker-compose \
    build-essential python3 dbus-user-session libpam-systemd
  systemctl disable nginx.service
  touch "$state/packages-v1"
fi

if ! test -f "$state/runtime-$revision"; then
  tar -xzf "$release/node.tgz" -C /usr/local
  install -m 0755 "$release/ttyd" /usr/local/bin/ttyd
  install -Dm0644 "$release/ttyd.LICENSE" /usr/local/share/doc/ttyd/LICENSE
  if ! test -d "$project"; then
    install -d -o nanoclaw -g nanoclaw "$user_home/.nanoclaw-install"
    runuser -u nanoclaw -- tar -xzf "$release/nanoclaw.tgz" --no-same-owner -C "$user_home/.nanoclaw-install"
    runuser -u nanoclaw -- git -C "$user_home/.nanoclaw-install" config user.name "NanoClaw"
    runuser -u nanoclaw -- git -C "$user_home/.nanoclaw-install" config user.email "nanoclaw@localhost"
    mv -T "$user_home/.nanoclaw-install" "$project"
  elif ! runuser -u nanoclaw -- git -C "$project" merge-base --is-ancestor "$revision" HEAD 2>/dev/null; then
    # Upstream protects configured checkouts with an upgrade tripwire. Its
    # transactional updater reconciles installed skills and database migrations.
    printf '%s\n' "$revision" > "$user_home/.nanoclaw-update-available"
    echo "A new NanoClaw release is available. Use /update-nanoclaw in the checkout." >&2
  fi
  touch "$state/runtime-$revision"
fi

usermod -aG docker nanoclaw
loginctl enable-linger nanoclaw
uid=$(id -u nanoclaw)
printf 'XDG_RUNTIME_DIR=/run/user/%s\nDBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%s/bus\n' "$uid" "$uid" > /run/nanoclaw-user.env
systemctl start "user@$uid.service"
systemctl enable --now docker.service
install -m 0755 "$release/console.sh" /usr/local/bin/nanoclaw-console
install -m 0755 "$release/ncl-dashboard" /usr/local/bin/ncl-dashboard
install -d -o nanoclaw -g nanoclaw "$project/tools"
runuser -u nanoclaw -- cp -R "$project/.claude/skills/add-clidash/add/tools/clidash" "$project/tools/"
if ! test -f "$project/tools/clidash/clidash.config.json"; then
  jq '.clis.ncl.bin = "/usr/local/bin/ncl-dashboard" | .execTimeoutMs = 30000' \
    "$project/tools/clidash/clidash.config.example.json" > "$project/tools/clidash/clidash.config.json"
  chown nanoclaw:nanoclaw "$project/tools/clidash/clidash.config.json"
fi
install -m 0644 "$release"/nanoclaw-{console,dashboard}.service /etc/systemd/system/
install -d /var/www/nanoclaw
install -m 0644 "$release/index.html" "$release/icon.png" /var/www/nanoclaw/
install -m 0644 "$release/nginx.conf" /etc/nginx/sites-available/nanoclaw
ln -sfn /etc/nginx/sites-available/nanoclaw /etc/nginx/sites-enabled/nanoclaw
rm -f /etc/nginx/sites-enabled/default

install -d -m 0700 /run/nanoclaw-seed
mount -o ro,nosuid,nodev,noexec /dev/disk/by-label/cidata /run/nanoclaw-seed
trap 'umount /run/nanoclaw-seed' EXIT
install -m 0640 -o root -g www-data /run/nanoclaw-seed/credentials /etc/nginx/nanoclaw.passwd
nginx -t
systemctl daemon-reload
systemctl start nanoclaw-console.service nanoclaw-dashboard.service
# On an emulated CPU systemd can start both processes well before they listen.
for url in http://127.0.0.1:7681/console/token http://127.0.0.1:4690/; do
  if ! curl --noproxy '*' --fail --silent --show-error --retry 40 --retry-connrefused \
      --retry-delay 2 --connect-timeout 2 --max-time 5 "$url" -o /dev/null; then
    journalctl --no-pager -n 25 -u nanoclaw-console -u nanoclaw-dashboard
    exit 1
  fi
done
systemctl start nginx.service
systemctl reload nginx.service
echo "NanoClaw console and dashboard are ready."
