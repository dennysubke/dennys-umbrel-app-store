#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal transfer
export SFTPGO_DEFAULT_ADMIN_PASSWORD=$(openssl rand -hex 32)
docker run -d --name files --network transfer --cap-drop ALL --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev --mount type=volume,target=/var/lib/sftpgo --mount type=volume,target=/srv/sftpgo -e SFTPGO_DEFAULT_ADMIN_PASSWORD -e SFTPGO_DATA_PROVIDER__CREATE_DEFAULT_ADMIN=true -e SFTPGO_DEFAULT_ADMIN_USERNAME=manager -e 'SFTPGO_HTTPD__BINDINGS__0__BRANDING__WEB_CLIENT__DISCLAIMER_NAME=SFTPGo source by Nicola Murino and contributors' -e SFTPGO_HTTPD__BINDINGS__0__BRANDING__WEB_CLIENT__DISCLAIMER_PATH=https://github.com/drakkan/sftpgo/tree/v2.8.0 -e 'SFTPGO_HTTPD__BINDINGS__0__BRANDING__WEB_ADMIN__DISCLAIMER_NAME=SFTPGo source by Nicola Murino and contributors' -e SFTPGO_HTTPD__BINDINGS__0__BRANDING__WEB_ADMIN__DISCLAIMER_PATH=https://github.com/drakkan/sftpgo/tree/v2.8.0 drakkan/sftpgo:v2.8.0@sha256:0696fa76dce518256ab2defbe64be3a2cc8ec3c64e419069ba35a877cc3f236a
for attempt in {1..45}; do docker exec files sftpgo ping >/dev/null 2>&1 && break; sleep 1; done
docker exec files sftpgo ping
docker exec files sh -ec 'mkdir -p /srv/sftpgo/data/river/Fieldwork /srv/sftpgo/data/river/Prints /srv/sftpgo/data/river/Maps; date -u > /srv/sftpgo/data/river/Survey.txt; du -h /srv/sftpgo/data/river > /srv/sftpgo/data/river/Inventory.txt'
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.transfer.IPAddress}}' files):8080"
