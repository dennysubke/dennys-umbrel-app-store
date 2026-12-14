#!/bin/sh
set -eu
bisq=/opt/bisq/bin/Bisq
export JAVA_TOOL_OPTIONS="-Dprism.order=sw -Duser.home=$HOME"

# Stop at the initial desktop. Never accept terms or create a funded profile.
JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS -Xshare:off -XX:DumpLoadedClassList=$HOME/startup.lst" \
    "$bisq" --appDataDir="$HOME/profile" > startup.log 2>&1 &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true' EXIT
for n in $(seq 1 180); do
    kill -0 "$pid" || { tail -20 startup.log; exit 1; }
    if xwininfo -root -tree | grep -q '"Bisq".*1200x710'; then
        sleep 2
        break
    fi
    sleep 1
done
grep -q 'Using JavaFX' startup.log || { tail -20 startup.log; exit 1; }
kill -TERM "$pid"
wait "$pid" || true
trap - EXIT
grep -q '^bisq/desktop/app/BisqAppMain ' startup.lst
JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS -Xshare:dump -XX:SharedClassListFile=$HOME/startup.lst -XX:SharedArchiveFile=$HOME/classes.jsa" \
    "$bisq" --help > dump.log 2>&1 || { tail -20 dump.log; exit 1; }
test -s classes.jsa
chmod 0444 classes.jsa
