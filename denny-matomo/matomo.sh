#!/bin/bash
set -euo pipefail
cd /var/www/html

installed() {
  local config=config/config.ini.php
  [[ -s "$config" ]] &&
    grep -q '^\[database\]' "$config" &&
    ! grep -q '^installation_in_progress[[:space:]]*=' "$config"
}

case "$1" in
  web)
    # The upstream entrypoint only copies the app when matomo.php is absent.
    # Publish the bundled manifest last so an interrupted copy is retried.
    src=/usr/src/matomo
    manifest=config/manifest.inc.php
    if [[ ! -s matomo.php ]] || ! cmp -s "$src/$manifest" "$manifest"; then
      tar -C "$src" --exclude="./$manifest" --exclude=./config/config.ini.php -cf - . |
        tar --no-same-owner -xf -
      cp "$src/$manifest" "$manifest"
    fi
    # Umbrel supplies new core files with the image. Keep site settings separate.
    cat > config/common.config.ini.php <<'INI'
; <?php exit; ?>
[General]
enable_auto_update = 0
INI
    if installed; then
      php console core:update --yes --no-interaction
    fi
    exec apache2-foreground
    ;;
  archive)
    trap 'exit 0' TERM INT
    while true; do
      delay=15
      if installed; then
        if php console core:archive --no-ansi --concurrent-requests-per-website=1; then
          delay=3600
        else
          echo "Archiving failed. Retrying in five minutes." >&2
          delay=300
        fi
      fi
      sleep "$delay" &
      wait "$!"
    done
    ;;
  *) exit 2 ;;
esac
