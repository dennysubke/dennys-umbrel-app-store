set -euo pipefail
docker run -d --name desktop -p 127.0.0.1:39101:3000 --shm-size=1g --security-opt no-new-privileges:true -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC -e HARDEN_DESKTOP=true -e DISABLE_DRI=true -e SELKIES_ENCODER=jpeg -e SELKIES_FRAMERATE=20 -e SELKIES_COMMAND_ENABLED=false -e SELKIES_WEBCAM_ENABLED=false -e SELKIES_GAMEPAD_ENABLED=false ghcr.io/linuxserver/mame:0.289dfsg1-0-ls89@sha256:865ce6582f3ae3b5edc3487639332cf77e6d527574231b93b0fbc66fbaabd8cd
trap 'docker rm -fv desktop' EXIT
curl -fsS --retry 30 --retry-delay 2 --retry-all-errors http://127.0.0.1:39101/ >/dev/null
docker exec -u abc desktop sh -ec 'dpkg-query -W mame; /usr/games/mame -version; /usr/games/mame -listfull | grep -Ei "test pattern|generic terminal|electronic calculator|training board|logic trainer|test fixture|skeleton|hardware tester" | head -15'
python .github/tests/mame/browser.py
docker exec -u abc desktop sh -ec 'cd /config; /usr/games/mame ssem -video none -sound none -nothrottle -seconds_to_run 2 -skip_gameinfo;grep -i ssem .mame/ui/favorites.ini; test -s .mame/cfg/ssem.cfg'
