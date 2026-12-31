set -eu
mkdir shots
docker network create --internal isolated
trap 'docker rm -fv lab db >/dev/null || true; docker network rm isolated >/dev/null' EXIT
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export JWT_SECRET=$(openssl rand -hex 32)
export DATABASE_URL="postgresql://hycanvas:${POSTGRES_PASSWORD}@db:5432/hycanvas?schema=public"
docker run -d --name db --network isolated -e POSTGRES_PASSWORD -e POSTGRES_DB=hycanvas -e POSTGRES_USER=hycanvas postgres:16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93
for i in {1..40}; do if docker exec db pg_isready -h 127.0.0.1 -U hycanvas -d hycanvas >/dev/null;then break;fi;sleep 1;done
docker run -d --name lab --network isolated --user 10001:0 --cap-drop ALL --security-opt no-new-privileges --tmpfs /app/.data/storage:uid=10001,gid=0,mode=0700 -e NODE_ENV=production -e COOKIE_SECURE=false -e DATABASE_URL -e JWT_SECRET hycanvas/hycanvas:0.4.1@sha256:c7866d7e4d557688c6a0b6a6dcac57287d20948bc2597d03971d3a9e0c0b87d8
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8005
curl --retry 9 --retry-connrefused --retry-max-time 95 -fsS "$url/healthz" -o /dev/null
unset POSTGRES_PASSWORD JWT_SECRET DATABASE_URL
python .github/tests/hycanvas/browser.py "$url" fresh
