set -eu
mkdir shots socket conf data -p 'library/Arcade/Polar Drift' 'library/Arcade/Signal Hill' 'library/Handheld/Orchid'
for d in library/*/*; do printf 'catalog fixture' > "$d/sample.rom"; done
printf '%s' '{"connection": {"port": 5101, "db_url": "postgresql://www-data@%2Fvar%2Frun%2Fpostgresql/retrom?sslmode=disable"}, "content_directories": [{"path": "/app/library", "storage_type": 1}], "telemetry": {"enabled": false}}' > conf/config.json
sudo chown -R 33:33 conf data
docker network create --internal isolated
trap 'docker rm -fv lab db >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name db --network none -v "$PWD/socket:/var/run/postgresql" -e POSTGRES_INITDB_ARGS=--auth-local=peer -e POSTGRES_PASSWORD="$(openssl rand -hex 32)" postgres:16-bookworm@sha256:13549a9e842d6c688c77087e518976f54fa998fb961eeb642e9f86ff0af27caa -c listen_addresses=''
for i in {1..60}; do if docker exec -u postgres db psql -X -qtAc 'select 1' postgres >/dev/null 2>&1 && docker exec db sh -c 'test "$(cat /proc/1/comm)" = postgres'; then break; fi; sleep 1; done
docker exec -u postgres db createuser --no-superuser --no-createdb --no-createrole www-data
docker exec -u postgres db createdb -O www-data retrom
docker exec -u 33 db psql -X -qtAc 'select current_user' retrom
docker run --rm --user 33:33 --cap-drop ALL -v "$PWD/data:/work" -v "$PWD/.github/tests/retrom/fetch.cjs:/fetch.cjs:ro" -w /work --entrypoint node ghcr.io/jmberesford/retrom-service:0.8.4@sha256:840c8f8da77f366a0b658661913352b860e5388d009ca4925f560ea6d200ffe5 /fetch.cjs
docker run --rm --user 33:33 --network none --cap-drop ALL -v "$PWD/data:/work" -w /work --entrypoint sh crazymax/7zip:26.06@sha256:d42eef7462c70095f630d7dc2d3aa616be1db7ac3a735cd8eb5c56b847e84170 -ec 'set -eu
if [ ! -f release.7z ]; then test -f public/emulator-js/package.json; exit; fi
printf '"'"'%s  release.7z\n'"'"' 07d451bc06fa3ad04ab30d9b94eb63ac34ad0babee52d60357b002bde8f3850b | sha256sum -c -
mkdir -p public
7zz x -y -ostaging release.7z >/dev/null
test -s staging/package.json
test -s staging/data/loader.js
test ! -e public/emulator-js
mv staging public/emulator-js
rm release.7z'
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 33:33 --workdir /tmp --tmpfs /tmp:rw,noexec,nosuid,size=32m,mode=1777 -v "$PWD/socket:/var/run/postgresql:ro" -v "$PWD/conf:/app/config" -v "$PWD/data:/app/data" -v "$PWD/library:/app/library:ro" --entrypoint /app/retrom-service ghcr.io/jmberesford/retrom-service:0.8.4@sha256:840c8f8da77f366a0b658661913352b860e5388d009ca4925f560ea6d200ffe5
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):5101
for i in {1..50}; do if curl -fs "$url/web/" -o /dev/null; then break; fi; if [ "$(docker inspect -f '{{.State.Running}}' lab)" != true ]; then docker logs lab 2>&1 | grep -Eo 'failed to open log file|could not connect|database error|failed to connect|[a-zA-Z ]{4,30}Error|permission denied|[Pp]ermission denied|No such file|unknown variant|missing field [a-z_]+|invalid type|[aA]uthentication failed|connection refused|failed to lookup|invalid port|unsupported|[a-z_/]+.rs:[0-9:]+' || true; exit 1; fi; sleep 1; done
python .github/tests/retrom/browser.py "$url" fresh
