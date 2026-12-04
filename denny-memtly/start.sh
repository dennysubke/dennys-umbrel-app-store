#!/bin/sh
set -eu

# Memtly downloads FFmpeg only when its install directory does not exist.
# Give each architecture its own cache and retry an interrupted first download.
export FFMPEG__InstallPath="/app/tool-cache/$(uname -m)/ffmpeg"
if [ -d "$FFMPEG__InstallPath" ] &&
   ! { "$FFMPEG__InstallPath/ffmpeg" -version && "$FFMPEG__InstallPath/ffprobe" -version; } >/dev/null 2>&1; then
  rm -rf -- "$FFMPEG__InstallPath"
fi
exec dotnet Memtly.Community.dll
