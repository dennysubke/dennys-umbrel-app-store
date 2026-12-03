#!/usr/bin/env bash
set -euo pipefail

work="$RUNNER_TEMP/workadventure-test"
case "$(uname -m)" in
  x86_64) arch=amd64; digest=41c390c706c4423d02c514918bcbcad2da0d1336d06ac7d62f74e04392925c0b ;;
  aarch64) arch=arm64; digest=89a7db39ba371bb64808c8961f892895953ddf0fcd3f514c750d367ec92dfc39 ;;
  *) echo 'Unsupported LiveKit test architecture' >&2; exit 1 ;;
esac
version=2.20.2
curl -fsSL --retry 3 "https://github.com/livekit/livekit-cli/releases/download/v${version}/lk_${version}_linux_${arch}.tar.gz" -o "$work/lk.tgz"
(cd "$work" && echo "$digest  lk.tgz" | sha256sum --check && tar -xzf lk.tgz lk)

export SSL_CERT_FILE="$work/ca.crt" LK_NO_SKILLS_PROMPT=1 LIVEKIT_LEGACY_AUTH=1
LIVEKIT_URL=$(cat "$work/origin")
LIVEKIT_API_KEY=$(docker exec wa-host docker exec denny-workadventure_back_1 printenv LIVEKIT_API_KEY)
LIVEKIT_API_SECRET=$(docker exec wa-host docker exec denny-workadventure_back_1 printenv LIVEKIT_API_SECRET)
export LIVEKIT_URL LIVEKIT_API_KEY LIVEKIT_API_SECRET
export NO_PROXY="${NO_PROXY:-},${LIVEKIT_URL#https://}"
room=workadventure-media-test
for attempt in $(seq 1 30); do
  if timeout 8 "$work/lk" room list >/dev/null 2>&1; then break; fi
  [[ $attempt -lt 30 ]] || { echo 'Authenticated room list through the app gateway failed' >&2; exit 1; }
  sleep 2
done
"$work/lk" room create "$room" >/dev/null
peers=()
cleanup() {
  for pid in "${peers[@]}"; do kill "$pid" 2>/dev/null || true; done
  timeout 12 "$work/lk" --yes room delete "$room" >/dev/null 2>&1 || true
}
trap cleanup EXIT
"$work/lk" room join --identity publisher --publish-demo "$room" >"$work/publisher.log" 2>&1 &
peers+=("$!")
"$work/lk" room join --identity listener --auto-subscribe "$room" >"$work/listener.log" 2>&1 &
peers+=("$!")
for attempt in $(seq 1 60); do
  if grep -Eq 'track subscribed.*publisher' "$work/listener.log"; then
    echo "The listener subscribed to the publisher's demo video through the packaged LiveKit server."
    exit 0
  fi
  if ! kill -0 "${peers[@]}" 2>/dev/null; then break; fi
  sleep 1
done
# Failures can include URLs with short-lived join tokens. Remove credentials before printing.
sed -E 's/[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{20,}/[redacted]/g' "$work/publisher.log" "$work/listener.log" >&2
exit 1
