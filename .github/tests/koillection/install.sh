set -eu
mkdir shots uploads jwt
sudo chown 1001:1001 uploads jwt
docker network create --internal isolated
trap 'docker rm -fv lab db >/dev/null || true; docker network rm isolated >/dev/null' EXIT
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export DB_PASSWORD="$POSTGRES_PASSWORD" APP_SECRET=$(openssl rand -hex 32) JWT_PASSPHRASE=$(openssl rand -hex 32)
docker run -d --name db --network isolated -e POSTGRES_PASSWORD -e POSTGRES_DB=koillection -e POSTGRES_USER=koillection postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for n in {1..60};do docker exec db pg_isready -h 127.0.0.1 -U koillection >/dev/null && break; sleep 1;done
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL --user 1001:1001 -e APP_SECRET -e JWT_PASSPHRASE -e DB_PASSWORD -e DB_NAME=koillection -e DB_DRIVER=pdo_pgsql -e DB_HOST=db -e DB_PORT=5432 -e DB_USER=koillection -e DB_VERSION=18 -e FRANKENPHP_SERVER_NAME=:8080 -v "$PWD/uploads:/uploads" -v "$PWD/jwt:/app/public/config/jwt" koillection/koillection:1.9.1@sha256:91e1a091deb973a9a4ec573fea420de6828792183754b99313e3d6e0da0f634f
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
for n in {1..90};do
  curl -fs "$url/" -o /dev/null && break
  if [ "$(docker inspect -f '{{.State.Running}}' lab)" != true ] || [ "$n" = 90 ];then
    docker logs lab 2>&1 | grep -Ei 'permission denied|^\*\*\*|^In .*php line|^Fatal error|^ERROR:' | cut -c1-90
    exit 1
  fi
  sleep 1
done
python .github/tests/koillection/browser.py "$url" fresh
