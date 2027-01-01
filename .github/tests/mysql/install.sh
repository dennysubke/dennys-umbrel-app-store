#!/usr/bin/env bash
set -euo pipefail
opts=(--network none --user 999:999 --cap-drop ALL --security-opt no-new-privileges --rm)
docker run "${opts[@]}" --entrypoint bash mysql:26.10.0.1@sha256:fc2e8fbc84d4faa389a761fa6033df1b4a40b21b4dc50b69eb5c2a8b0ac8adc3 -ec 'mysqld --version; rpm -q mysql-community-server-minimal; test -n "$(< /proc/sys/kernel/random/uuid)"'
docker run "${opts[@]}" --entrypoint php phpmyadmin:5.2.3-apache@sha256:f56eda31dc741a8e2e785ca74afc825e368f1f6dc4ee2f85e70e69c47de5f0c1 -r 'echo file_exists("/var/www/html/libraries/classes/Version.php")?"Version file found":"Missing version file";'
