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
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 33:33 --workdir /tmp --tmpfs /tmp:rw,noexec,nosuid,size=32m,mode=1777 -v "$PWD/socket:/var/run/postgresql:ro" -v "$PWD/conf:/app/config" -v "$PWD/data:/app/data" -v "$PWD/library:/app/library:ro" --entrypoint /app/retrom-service ghcr.io/jmberesford/retrom-service:0.8.4@sha256:840c8f8da77f366a0b658661913352b860e5388d009ca4925f560ea6d200ffe5
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):5101
for i in {1..50}; do if curl -fs "$url/web/" -o /dev/null; then break; fi; if [ "$(docker inspect -f '{{.State.Running}}' lab)" != true ]; then docker logs lab 2>&1 | grep -Eo 'failed to open log file|could not connect|database error|failed to connect|[a-zA-Z ]{4,30}Error|permission denied|[Pp]ermission denied|No such file|unknown variant|missing field [a-z_]+|invalid type|[aA]uthentication failed|connection refused|failed to lookup|invalid port|unsupported|[a-z_/]+.rs:[0-9:]+' || true; exit 1; fi; sleep 1; done
python .github/tests/retrom/browser.py "$url" fresh
