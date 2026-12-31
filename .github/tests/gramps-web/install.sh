set -eu
mkdir shots
docker network create --internal isolated
trap 'docker rm -fv lab queue >/dev/null || true; docker network rm isolated >/dev/null' EXIT
docker run -d --name queue --network isolated valkey/valkey:8-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1
docker run -d --name lab --network isolated --security-opt no-new-privileges --cap-drop ALL -e 'GRAMPSWEB_TREE=Family Archive' -e GRAMPSWEB_DISABLE_TELEMETRY=True -e GRAMPSWEB_CELERY_CONFIG__broker_url=redis://queue:6379/0 -e GRAMPSWEB_CELERY_CONFIG__result_backend=redis://queue:6379/0 -e GRAMPSWEB_RATELIMIT_STORAGE_URI=redis://queue:6379/1 -e GUNICORN_NUM_WORKERS=2 ghcr.io/gramps-project/grampsweb:26.12.1@sha256:f56a7e70b249b7cf2c740ae18efe90a736f9c1405e9e29656447cc84956bdba0
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):5000
curl --retry 9 --retry-connrefused --retry-max-time 95 -fsS "$url/" -o /dev/null
python .github/tests/gramps-web/browser.py "$url" fresh
