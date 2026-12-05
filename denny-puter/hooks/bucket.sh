#!/bin/sh
set -eu
export HOME=/tmp
umask 077
rc alias set local http://storage:9000 puter-storage "${PUTER_SEED}" >/dev/null
rc bucket create --ignore-existing local/puter-local
# The old release stored each object's bytes under its UUID. Copy only before
# first launch, so a later restart cannot resurrect a user's deleted files.
if [ ! -e /var/puter/.objects-imported ]; then
  if [ -d /legacy/storage ]; then
    rc mirror --overwrite /legacy/storage/ local/puter-local/
  fi
  touch /var/puter/.objects-imported
fi
