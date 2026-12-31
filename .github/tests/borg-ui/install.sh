set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ainullcode/borg-ui:2.4.15@sha256:199d7e8b7ea351cc5d3b430010175529194fcf434b2f7c55901d0956066b77f0
docker network create --internal studio
mkdir -p files
printf 'Observation 42: two herons at low tide.\n' >files/notes.txt
chmod 755 files; chmod 644 files/notes.txt
export INITIAL_ADMIN_PASSWORD
INITIAL_ADMIN_PASSWORD=$(openssl rand -hex 24)
docker run -d --name lab --hostname field-station --network studio --cap-drop ALL --security-opt no-new-privileges --user 1001:1001 --tmpfs /data:uid=1001,gid=1001 --tmpfs /backups:uid=1001,gid=1001 --tmpfs /var/log/borg:uid=1001,gid=1001 -v "$PWD/files:/local/files:ro" -e INITIAL_ADMIN_PASSWORD -e HOME=/data/home -e BORG_CACHE_DIR=/data/cache -e BORG_CONFIG_DIR=/data/config -e BORG_SECURITY_DIR=/data/security -e BORG_KEYS_DIR=/data/borg_keys -e SSH_HOME_DIR=/data/ssh_keys -e ENABLE_STARTUP_LICENSE_SYNC=false --entrypoint /bin/sh ainullcode/borg-ui:2.4.15@sha256:199d7e8b7ea351cc5d3b430010175529194fcf434b2f7c55901d0956066b77f0 -ec 'umask 077
mkdir -p /data/home /data/cache /data/config /data/security /data/borg_keys /data/ssh_keys
python3 -m app.database.db_upgrade
exec gunicorn app.main:app --bind 0.0.0.0:8081 --workers 1 --worker-class app.gunicorn_worker.BorgUIWorker --timeout 0 --graceful-timeout 30 --worker-tmp-dir /dev/shm --access-logfile /dev/null --error-logfile -'
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:8081/health" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:8081/health" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; exit 1; }
python3 .github/tests/borg-ui/browser.py http://127.0.0.1:8081 fresh "$ip"
