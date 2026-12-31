set -eu
mkdir shots adm_my_files adm_plugins themes
docker network create --internal --subnet 172.30.94.0/24 isolated
trap 'docker rm -fv lab db >/dev/null 2>&1 || true; docker network rm isolated >/dev/null' EXIT
export MARIADB_ROOT_PASSWORD=$(openssl rand -hex 32)
export MARIADB_PASSWORD=$(openssl rand -hex 32)
export ADMIDIO_DB_PASSWORD="$MARIADB_PASSWORD"
flags=(--network isolated --security-opt no-new-privileges --cap-drop NET_RAW)
docker run -d --name db "${flags[@]}" -e MARIADB_ROOT_PASSWORD -e MARIADB_PASSWORD -e MARIADB_DATABASE=admidio -e MARIADB_USER=admidio mariadb:11.8.10@sha256:2b25eed044d8a905fc485627cd479a424b44561ae5f5a39b63cc3e89edbb20d8
for step in {1..60};do if docker exec db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1;then break;fi;sleep 2;done
docker exec db healthcheck.sh --connect --innodb_initialized
ip=172.30.94.20
url=http://$ip:8080
mounts=()
for dir in adm_my_files adm_plugins themes;do mounts+=(-v "$PWD/$dir:/opt/app-root/src/$dir");done
docker run -d --name lab "${flags[@]}" --ip "$ip" "${mounts[@]}" -e ADMIDIO_DB_HOST=db:3306 -e ADMIDIO_DB_NAME=admidio -e ADMIDIO_DB_USER=admidio -e ADMIDIO_DB_PASSWORD -e ADMIDIO_ROOT_PATH="$url" admidio/admidio:5.0.20@sha256:d93f84dc29a8fb82073783cf969f3e6855e68053f3915ce7a05da005c64ce9e2
for step in {1..60};do if curl -fs "$url/dockerscripts/healthcheck.sh" -o /dev/null;then break;fi;sleep 2;done
if ! docker exec lab test -s /opt/app-root/src/adm_my_files/config.php;then
 docker logs lab 2>&1 | grep -Eio 'permission denied|not permitted|cannot start|fatal error|not found|refused|not writable' | sort -u || true
 exit 1
fi
python .github/tests/admidio/browser.py "$url" fresh
