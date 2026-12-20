#!/bin/bash
# Exercise the actual SDL client on a second virtual display. Type through
# Moonlight into the streamed terminal and confirm the file on the server.
set -euo pipefail
trap 'echo "Moonlight check failed on line $LINENO" >&2' ERR
target=${1:-Terminal}
export SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$RUNNER_TEMP/received.raw" LIBGL_ALWAYS_SOFTWARE=1
inside() { docker exec sunshine-host docker exec denny-sunshine_host_1 "$@"; }
log="$RUNNER_TEMP/moonlight.log"
timeout 70 "$MOON" stream -port 27989 -platform sdl -720 -fps 30 -bitrate 2000 -windowed -app "$target" 127.0.0.1 >"$log" 2>&1 &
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
  if window=$(xdotool search --onlyvisible --name '^Moonlight$' | head -1) &&
     [[ -n $window ]]; then break; fi
  sleep 1
done
test -n "$window"
xdotool windowfocus "$window"
# Wait for the selected program's window on the server as well as the
# client-side SDL window. Ignore IceWM's small toolbar icon for XTerm.
case "$target" in
  Terminal) match='"xterm" "XTerm"' ;;
  OpenTTD) match='"OpenTTD' ;;
  Net) match='"Net"|sgt-net' ;;
  *) exit 2 ;;
esac
for i in {1..25}; do
  kill -0 "$pid"
  if inside xwininfo -root -tree | grep -Ei "$match"; then break; fi
  sleep 1
done
inside xwininfo -root -tree | grep -Ei "$match"
sleep 3
if [[ $target != Terminal ]]; then
  colors=$(import -window root -resize 180x100 -format '%k' info:)
  test "$colors" -gt 8
  echo "Verified $target on the virtual desktop and Moonlight display"
  exit 0
fi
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
    # Catch a button event on the virtual display only. XTest works without
    # exposing host input devices to the application.
    inside sh -c 'timeout 15s stdbuf -oL xev -geometry 1210x640+10+10 -event button > /tmp/inputs' &
    for retry in {1..10}; do
      sleep 1
      xdotool mousemove --window "$window" 450 310 click 1
      if inside grep -q 'ButtonPress event' /tmp/inputs; then
        echo "Received mouse button event over Moonlight"
        exit 0
      fi
    done
    exit 1
  fi
  sleep 1
done
exit 1
