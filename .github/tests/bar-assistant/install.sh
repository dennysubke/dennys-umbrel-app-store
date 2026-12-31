set -eu
mkdir shots state index
docker network create --internal isolated
trap 'docker rm -fv lab api search >/dev/null 2>&1 || true; docker network rm isolated >/dev/null' EXIT
sudo chown 33:33 state
sudo chown 1000:1000 index
export MEILI_MASTER_KEY=$(openssl rand -hex 32)
export MEILISEARCH_KEY="$MEILI_MASTER_KEY"
export APP_KEY="base64:$(openssl rand -base64 32)"
flags=(--network isolated --security-opt no-new-privileges --cap-drop ALL)
addr() { docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' "$1"; }
docker run -d --name search "${flags[@]}" --user 1000:1000 -v "$PWD/index:/meili_data" -e MEILI_MASTER_KEY -e MEILI_NO_ANALYTICS=true -e MEILI_ENV=production getmeili/meilisearch:v1.60.2@sha256:b157ba34b1b66bd0a9bfe88a67b50bcd75048a33eea23d5b3a421b42de9fcc64
curl -fsS --retry 9 --retry-connrefused --retry-max-time 80 "http://$(addr search):7700/health" -o /dev/null
docker run -d --name lab "${flags[@]}" -e API_URL=/bar -e MEILISEARCH_URL=/search -e ALLOW_REGISTRATION=true -e DEFAULT_LOCALE=en-US -v "$PWD/.github/tests/bar-assistant/default.conf:/etc/nginx/conf.d/default.conf:ro" barassistant/salt-rim:5.15.1@sha256:ec316d168789fbd16a36c40a390e594c516df9a40ebbb56cc2948b556e1ecd2e
url=http://$(addr lab):8080
docker run -d --name api "${flags[@]}" -v "$PWD/state:/var/www/cocktails/storage/bar-assistant" -e APP_KEY -e MEILISEARCH_KEY -e MEILISEARCH_HOST=http://search:7700 -e APP_URL="$url/bar" -e CACHE_DRIVER=file -e SESSION_DRIVER=file -e QUEUE_CONNECTION=sync -e ALLOW_REGISTRATION=true -e PHP_MAX_EXECUTION_TIME=240 -e PHP_MEMORY_LIMIT=512M barassistant/server:6.17.1@sha256:352b5d4ad44591093166a936bb81a5847bd77bb5c38b28952733738634941f9b
for step in {1..100}; do
  if curl -fs "$url/bar/api/server/version" -o /dev/null; then break; fi
  sleep 2
done
for server in lab api search; do docker inspect -f '{{.Name}} {{.State.Status}} {{.State.ExitCode}}' "$server"; done
if ! curl -fs "$url/bar/api/server/version" -o /dev/null; then
 for server in lab api search; do docker logs "$server" 2>&1 | grep -Eio 'permission denied|migration failed|connection refused|unable to request|no such file|unknown directive|read-only file system|could not find driver|not writable|address in use|not found' | sort -u || true; done
 exit 1
fi
python .github/tests/bar-assistant/browser.py "$url" fresh
