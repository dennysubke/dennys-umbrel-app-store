#!/usr/bin/env bash
# Use Jitsi's own sample scenes as two virtual cameras on the preview runner.
# Browser checks also work offline with Chromium's standard test pattern.
set -euo pipefail
out="$RUNNER_TEMP/jitsi-meet"
mkdir -p "$out"
cd "$out"
base="https://raw.githubusercontent.com/jitsi/jitsi-meet/stable/jitsi-meet_11509/ios/fastlane/screenshots"
if ! command -v ffmpeg >/dev/null; then
  python3 -m pip install --only-binary=:all: imageio-ffmpeg==0.6.0
  ffmpeg=$(python3 -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')
else
  ffmpeg=ffmpeg
fi

camera() {
  local file=$1 digest=$2 crop=$3 output=$4
  curl -fsSL --max-time 30 --retry 1 "$base/$file" -o "$file"
  echo "$digest  $file" | sha256sum --check
  "$ffmpeg" -nostdin -loglevel error -y -loop 1 -framerate 25 -i "$file" \
    -vf "crop=$crop,scale=1280:720,setsar=1,format=yuv420p" -frames:v 5 -f yuv4mpegpipe "$output.tmp"
  mv "$output.tmp" "$output"
}
camera iPad-9.7-inch-In-Call-1.png 7b82d05b664f83456b1dbce0a7e58945206876797a9699a18d0d3171d4924b39 1536:864:0:326 host.y4m
camera iPadCall.png 6d5c3109ddb2d3b035126bbb90ddb58c793bfa7b88b9110e230643de45851867 2464:1386:126:406 guest.y4m
