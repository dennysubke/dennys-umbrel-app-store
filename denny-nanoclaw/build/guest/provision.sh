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
  touch "$state/packages-v1"
fi

if ! test -f "$state/runtime-$revision"; then
  tar -xzf "$release/node.tgz" -C /usr/local
  install -m 0755 "$release/ttyd" /usr/local/bin/ttyd
  if ! test -d "$project"; then
    install -d -o nanoclaw -g nanoclaw "$user_home/.nanoclaw-install"
    runuser -u nanoclaw -- tar -xzf "$release/nanoclaw.tgz" --no-same-owner -C "$user_home/.nanoclaw-install"
    mv -T "$user_home/.nanoclaw-install" "$project"
  elif ! runuser -u nanoclaw -- git -C "$project" merge-base --is-ancestor "$revision" HEAD; then
    # A configured checkout may contain installed skills. Keep it intact if a merge is necessary.
    runuser -u nanoclaw -- git -C "$project" fetch origin "$revision"
    if runuser -u nanoclaw -- git -C "$project" merge --ff-only "$revision"; then
      runuser -u nanoclaw -- bash -c 'cd "$1" && HUSKY=0 pnpm install --frozen-lockfile && pnpm run build' -- "$project"
    else
      echo "Local NanoClaw changes need the upstream /update-nanoclaw assistant before moving to $revision." >&2
    fi
  fi
  touch "$state/runtime-$revision"
fi

usermod -aG docker nanoclaw
loginctl enable-linger nanoclaw
systemctl enable --now docker.service
install -m 0755 "$release/console.sh" /usr/local/bin/nanoclaw-console
install -d -o nanoclaw -g nanoclaw "$project/tools"
runuser -u nanoclaw -- cp -R "$project/.claude/skills/add-clidash/add/tools/clidash" "$project/tools/"
if ! test -f "$project/tools/clidash/clidash.config.json"; then
  runuser -u nanoclaw -- cp "$project/tools/clidash/clidash.config.example.json" "$project/tools/clidash/clidash.config.json"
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
systemctl enable --now nanoclaw-console.service nanoclaw-dashboard.service nginx.service
systemctl reload nginx.service
echo "NanoClaw console and dashboard are ready."
