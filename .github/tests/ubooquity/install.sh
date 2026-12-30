set -euo pipefail
python .github/tests/ubooquity/books.py "$RUNNER_TEMP/titles"
chmod -R a+rX "$RUNNER_TEMP/titles"
docker run -d --name shelf --security-opt no-new-privileges:true -p 127.0.0.1:39101:2202 -v "$RUNNER_TEMP/titles:/comics:ro" -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC --entrypoint /bin/sh ghcr.io/linuxserver/ubooquity:3.1.0-ls105@sha256:388c2fc891cc232a0a388c24bfd3745b8f079087503f79f0160ce2e9bc12737d -ec 'jq '"'"'.reverseProxyPrefix="" | .isFilesProviderEnabled=false | .filesPaths=[]'"'"' /defaults/preferences.json >/tmp/library.json
        cp /tmp/library.json /defaults/preferences.json
        exec /init'
trap 'docker rm -fv shelf' EXIT
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://127.0.0.1:39101/ >/dev/null
python .github/tests/ubooquity/scenario.py
