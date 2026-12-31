#!/bin/bash
set -euo pipefail
cd /opt/drupal/web
export HOME=/tmp
export PATH="/opt/drupal/vendor/bin:$PATH"
private=/var/lib/farm
settings=sites/default/settings.php
stage=preparation
trap 'echo "farmOS stopped at $stage" >&2' ERR
if [[ ! -e $private/ready ]]; then
  if [[ -e $private/records.sqlite || -e $settings ]]; then
    echo 'Incomplete state; restore both mounts together.' >&2
    exit 1
  fi
  mkdir -p "$private/files"
  stage=install
  drush -y site:install farm --db-url='sqlite://localhost//var/lib/farm/records.sqlite?module=sqlite' --site-name='Orchard Farm' --account-name=manager --account-mail=manager@example.invalid --site-mail=manager@example.invalid --account-pass="${FARM_PASSWORD:?}" 2>&1 | { grep -oEi 'permission denied|not found|unable to open database file|SQLSTATE\[[0-9A-Z]+\]|already exists|could not find driver|not installed|missing dependency|cannot be installed|not writable|unknown database|not supported|could not be found|requires PHP|syntax error|could not resolve|does not exist' || true; }
  stage=storage
  test -s "$private/records.sqlite"
  chmod u+w "$settings"
  printf '%s\n' "\$settings['file_private_path'] = '/var/lib/farm/files';" >> "$settings"
  chmod 440 "$settings"
  stage=modules
  drush -y en farm_equipment farm_maintenance farm_observation automated_cron 2>&1 | { grep -oEi 'permission denied|not found|unable to open database file|SQLSTATE\[[0-9A-Z]+\]|already exists|could not find driver|not installed|missing dependency|cannot be installed|not writable|unknown database|not supported|could not be found|requires PHP|syntax error|could not resolve|does not exist' || true; }
  drush cr 2>&1 | { grep -oEi 'permission denied|not found|unable to open database file|SQLSTATE\[[0-9A-Z]+\]|already exists|could not find driver|not installed|missing dependency|cannot be installed|not writable|unknown database|not supported|could not be found|requires PHP|syntax error|could not resolve|does not exist' || true; }
  touch "$private/ready"
fi
unset FARM_PASSWORD
stage=validation
test -s "$settings" && test -s "$private/records.sqlite" || exit 1
exec apache2-foreground
