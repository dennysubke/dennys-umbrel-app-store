#!/bin/bash
# Exercise the actual SDL client on a second virtual display. Type through
# Moonlight into the streamed terminal and confirm the file on the server.
set -euo pipefail
trap 'echo "Moonlight check failed on line $LINENO" >&2' ERR
export SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$RUNNER_TEMP/received.raw" LIBGL_ALWAYS_SOFTWARE=1
inside() { docker exec sunshine-host docker exec denny-sunshine_host_1 "$@"; }
log="$RUNNER_TEMP/moonlight.log"
timeout 70 "$MOON" stream -port 27989 -platform sdl -720 -fps 30 -bitrate 2000 -windowed -app Terminal 127.0.0.1 >"$log" 2>&1 &
pid=$!
cleanup() {
  kill "$pid" 2>/dev/null || true
  wait "$pid" || true
  "$MOON" quit -port 27989 127.0.0.1 || true
  tail -25 "$log" | grep -Eiv 'key|token|password|pin|cert|cookie|secret' || true
}
trap cleanup EXIT
for i in {1..30}; do
  kill -0 "$pid"
  if window=$(xdotool search --onlyvisible --name '^Moonlight
  sleep 1
done
test -n "$window"
xdotool windowfocus "$window"
sleep 4
# Send a short 440 Hz tone to the desktop's current output.
python3 - <<'PY' | docker exec -i sunshine-host docker exec -i denny-sunshine_host_1 pacat --playback --raw --rate=48000 --channels=2 --format=s16le
import math, struct, sys
sys.stdout.buffer.write(b"".join(struct.pack("<h", int(math.sin(i * 2 * math.pi * 440 / 48000) * 9500)) * 2 for i in range(48000)))
PY
sleep 1
colors=$(import -window root -resize 180x100 -format '%k' info:)
echo "Moonlight screen colors $colors"
test "$colors" -gt 8
echo "Testing Moonlight input"
xdotool key --delay 100 t o u c h space v e r i f i e d
xdotool key Return
for i in {1..12}; do
  if inside test -f /home/ubuntu/verified; then
    echo "Verified H.264 playback and keyboard input over Moonlight"
    python3 - <<'PY'
import os, array
pcm = array.array('h', open(os.environ["SDL_DISKAUDIOFILE"], 'rb').read())
assert max(pcm, default=0) > 500
print('Audio reached the Moonlight decoder')
PY
    exit 0
  fi
  sleep 1
done
exit 1
 | head -1) &&
     inside xwininfo -root -tree | grep -i '"xterm" "XTerm"'; then break; fi
  sleep 1
done
window=$(xdotool search --onlyvisible --name Moonlight | head -1)
xdotool windowfocus "$window"
sleep 4
colors=$(import -window root -resize 180x100 -format '%k' info:)
echo "Moonlight screen colors $colors"
test "$colors" -gt 8
xdotool type --delay 100 'touch verified'
xdotool key Return
for i in {1..12}; do
  if inside test -f /home/ubuntu/verified; then
    echo "Verified H.264 playback and keyboard input over Moonlight"
    exit 0
  fi
  sleep 1
done
exit 1
