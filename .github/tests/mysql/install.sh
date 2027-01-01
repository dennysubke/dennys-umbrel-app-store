#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export MYSQL_ROOT_PASSWORD MYSQL_PASSWORD
MYSQL_ROOT_PASSWORD=$(openssl rand -hex 32)
MYSQL_PASSWORD=$(openssl rand -hex 24)
opts=(--network library --cap-drop ALL --security-opt no-new-privileges)
docker run -d --name db "${opts[@]}" --user 999:999 --tmpfs /var/lib/mysql:uid=999,gid=999,mode=0700 -e MYSQL_ROOT_PASSWORD -e MYSQL_ROOT_HOST=localhost -e MYSQL_USER=studio -e MYSQL_PASSWORD -e MYSQL_DATABASE=studio mysql:26.10.0.1@sha256:fc2e8fbc84d4faa389a761fa6033df1b4a40b21b4dc50b69eb5c2a8b0ac8adc3 --mysqlx=OFF
unset MYSQL_ROOT_PASSWORD
chmod 644 local.php
docker run -d --name web "${opts[@]}" --ip 172.26.31.10 --user 33:33 --tmpfs /var/run/apache2:uid=33,gid=33 --tmpfs /var/lock/apache2:uid=33,gid=33 -e PMA_HOST=db -v "$PWD/local.php:/etc/phpmyadmin/conf.d/local.php:ro" phpmyadmin:5.2.3-apache@sha256:f56eda31dc741a8e2e785ca74afc825e368f1f6dc4ee2f85e70e69c47de5f0c1
for n in {1..60}; do
  for svc in web db;do
    if [[ $(docker inspect -f '{{.State.Running}}' "$svc") != true ]];then
      docker logs "$svc" 2>&1 | grep -Eo 'Permission denied|Operation not permitted|AH[0-9]+|MY-[0-9]+|unknown variable|Read-only file system' | sort -u || :
      exit 1
    fi
  done
  if docker exec db mysqladmin ping --host=127.0.0.1 --silent && curl -fs http://172.26.31.10/ -o /dev/null;then break;fi
  sleep 2
done
python -u scenario.py
