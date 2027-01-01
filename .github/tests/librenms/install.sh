#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export DB_PASSWORD MARIADB_PASSWORD LIBRENMS_SNMP_COMMUNITY FIXTURE
DB_PASSWORD=$(openssl rand -hex 24); MARIADB_PASSWORD=$DB_PASSWORD; LIBRENMS_SNMP_COMMUNITY=$(openssl rand -hex 16); FIXTURE=Aa3-$(openssl rand -hex 16)
opts=(--network library --security-opt no-new-privileges)
docker run -d --name db "${opts[@]}" --cap-drop ALL --user 999:999 --tmpfs /var/lib/mysql:uid=999,gid=999 -e MARIADB_DATABASE=librenms -e MARIADB_USER=librenms -e MARIADB_PASSWORD -e MARIADB_ROOT_HOST=localhost -e MARIADB_ROOT_PASSWORD_FILE=/proc/sys/kernel/random/uuid mariadb:12.3.4@sha256:b34e1f2b9d369e43e98f3345357ad009bbbe05ccba97c83f1ee616b6f614d021 --innodb-file-per-table=1 --lower-case-table-names=0 --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
docker run -d --name redis --network-alias app_proxy "${opts[@]}" --cap-drop ALL --user 999:999 --tmpfs /data:uid=999,gid=999 redis:7.2.17-alpine@sha256:2f66de68111e64c3927859f158f8e666066dae2b97d9f82770a6f37a5aa1c335 redis-server --save ''
app=("${opts[@]}" --cap-drop AUDIT_WRITE --cap-drop MKNOD --cap-drop SETFCAP --cap-drop SETPCAP --cap-drop SYS_CHROOT -v nms:/data -e DB_PASSWORD -e DB_HOST=db -e DB_TIMEOUT=120 -e LIBRENMS_SNMP_COMMUNITY -e REDIS_HOST=redis -e CACHE_DRIVER=redis -e SESSION_DRIVER=redis -e LISTEN_IPV6=false)
image=librenms/librenms:26.12.2@sha256:8be9c44610046c425789dd180e062d7962b7686ff106ac67c0e48949129e5760
chmod 644 launch.sh
docker run -d --entrypoint /bin/sh -v "$PWD/launch.sh:/usr/local/bin/umbrel-launch:ro" --name web --network-alias atlas --hostname atlas --ip 172.26.31.10 "${app[@]}" "$image" /usr/local/bin/umbrel-launch
fail() {
  for svc in web db redis dispatcher;do docker logs "$svc" 2>&1 |grep -Eo 'Permission denied|Operation not permitted|No such file|Read-only file system|ERROR: Failed to connect|[a-zA-Z]+Exception|Database ready|Enabling First Run Wizard|Updating database schema|Clear cache|Setting Nginx configuration|Dispatcher configuration ready|Access denied|Unknown database|Unknown column' |sort -u || :;done
}
trap fail ERR
for n in {1..70}; do
  if curl -sSf --max-time 4 http://172.26.31.10:8000/ -o /dev/null 2>/dev/null;then break;fi
  for svc in db web redis; do test "$(docker inspect -f '{{.State.Running}}' "$svc")" = true;done
  sleep 2
done
curl -fsS http://172.26.31.10:8000/ -o /dev/null
echo 'Web ready'
docker run -d --name dispatcher --hostname dispatcher "${app[@]}" -e SIDECAR_DISPATCHER=1 -e DISPATCHER_NODE_ID=worker1 "$image"
python -u scenario.py
docker exec dispatcher /usr/local/bin/healthcheck > /dev/null
docker exec web /usr/local/bin/healthcheck > /dev/null
