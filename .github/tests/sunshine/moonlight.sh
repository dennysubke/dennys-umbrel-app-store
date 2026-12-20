#!/bin/bash
set -euo pipefail
sudo apt-get -o Acquire::Retries=3 -o Acquire::https::Timeout=15 -o Acquire::http::Timeout=15 update -qq
sudo apt-get install -y --no-install-recommends build-essential cmake pkg-config \
  libopus-dev libevdev-dev libudev-dev libsdl2-dev libavcodec-dev libavutil-dev \
  libavahi-client-dev libssl-dev libexpat1-dev uuid-dev libcurl4-openssl-dev \
  xvfb xauth xdotool imagemagick libnss3-tools
cd "$RUNNER_TEMP"
git init -q moonlight
cd moonlight
git remote add origin https://github.com/moonlight-stream/moonlight-embedded.git
git fetch -q --depth=1 origin 4211b71b6b1e27a6922699694b75f7d87def6e6f
git checkout -q --detach FETCH_HEAD
git submodule update -q --init --recursive
cmake -S . -B build -DENABLE_X11=OFF -DENABLE_CEC=OFF -DENABLE_PULSE=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 3 > "$RUNNER_TEMP/moonlight-build.log" 2>&1 || { tail -50 "$RUNNER_TEMP/moonlight-build.log"; exit 1; }
./build/moonlight help | head -15 || true
