set -euo pipefail
mkdir shots data
if ! command -v ffmpeg >/dev/null;then sudo apt-get -qq update;sudo apt-get -qq install --no-install-recommends ffmpeg;fi
python .github/tests/cliparr/movie.py | ffmpeg -loglevel error -f rawvideo -pix_fmt rgb24 -s 960x540 -r 12 -i - -an -c:v libvpx-vp9 -threads 2 -speed 6 -row-mt 1 -pix_fmt yuv420p -g 12 -y Ridge.webm
sudo chown 65532:65532 data
trap 'docker rm -fv lab >/dev/null || true' EXIT
export APP_KEY="$(openssl rand -hex 32)"
docker run -d --name lab --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop ALL --security-opt no-new-privileges -e APP_KEY -p 127.0.0.1:7171:7171 -v "$PWD/data:/data" ghcr.io/techsquidtv/cliparr:3.1.4@sha256:378f8503966fd0b56aca69136a78b73d6724cd02dcceac0591363df70cc20c2a
url=http://127.0.0.1:7171
for attempt in {1..75};do
  if curl --max-time 3 -fs "$url/api/health" -o /dev/null;then break;fi
  if [[ $(docker inspect -f '{{.State.Running}}' lab) != true ]];then docker logs lab 2>&1 | grep -Eo 'SQLITE_[A-Z]+|[A-Z]+Error|EACCES|EPERM|permission denied' || true;exit 1;fi
  sleep 1
done
curl -fsS "$url/api/health" -o /dev/null
python .github/tests/cliparr/browser.py "$url" fresh
