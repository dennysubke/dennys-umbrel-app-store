set -eu
cd denny-gramps-web
export APP_DATA_DIR=$PWD DEVICE_DOMAIN_NAME=umbrel.local APP_PROXY_PORT=6866
export APP_DENNY_GRAMPS_WEB_GRAMPSWEB_SECRET_KEY=$(openssl rand -hex 32)
python3 -c 'import yaml;d=yaml.safe_load(open("docker-compose.yml"));del d["services"]["app_proxy"];d["networks"]["frontend"]={"internal":True};print(yaml.safe_dump(d))' > isolated.yml
c(){ docker compose -f isolated.yml "$@"; }
trap 'c down -v' EXIT
c config -q
c pull --quiet
for phase in original owner;do
  echo "$phase"
  if [[ $phase == owner ]];then
    c run --rm --no-deps --entrypoint sh --cap-add CHOWN web -ec 'chown 0:0 /app/users /app/indexdir /app/cache /app/media /app/thumbnail_cache /root/.gramps/grampsdb /tmp'
  fi
  c run --rm --no-deps --entrypoint sh web -ec 'id -u; for f in /app/users /app/indexdir /app/cache /app/media /app/thumbnail_cache /root/.gramps/grampsdb /tmp;do stat -c "%u:%g %a %n" "$f"; test -w "$f" || echo readonly;done'
  if c up -d --wait --wait-timeout 80 web; then
    c up -d --wait --wait-timeout 145 worker
    c exec -T worker celery -A gramps_webapi.celery inspect ping --timeout 8 | grep -c pong
    break
  fi
  c logs web 2>&1 | grep -Eio 'permission denied|unable to open database file|operationalerror|read-only|cannot open|filenotfounderror|modulenotfounderror|EACCES' | sort | uniq -c || true
  c stop web
  if [[ $phase == owner ]]; then exit 1;fi
done
