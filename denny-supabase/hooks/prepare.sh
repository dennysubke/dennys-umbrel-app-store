#!/bin/bash
# Runs offline as a required Compose init job. A failed hook alone would not
# prevent Umbrel from starting an empty database alongside existing files.
set -Eeuo pipefail
umask 077
die() { echo "Supabase data check failed: $*" >&2; exit 1; }
case "$DATABASE_PROFILE" in
  pg15) major=15 ;;
  pg17) major=17 ;;
  *) die 'Invalid PostgreSQL profile' ;;
esac
cd /state
for directory in db config storage snippets functions; do
  [[ ! -L "$directory" ]] || die "unexpected link at $directory"
  mkdir -p "$directory"
done
if [[ ! -e .prepared ]]; then
  if [[ -f /legacy/db/data/PG_VERSION ]]; then
    [[ "$major" == 15 && $(cat /legacy/db/data/PG_VERSION) == 15 ]] || die 'Unsupported previous PostgreSQL major'
    [[ -s /legacy/db/data/global/pg_control ]] || die 'Incomplete previous database'
    [[ -s /old-config/pgsodium_root.key ]] || die 'Restore the previous db-config volume, including pgsodium_root.key, before updating'
    [[ ! -f /legacy/db/data/postmaster.pid ]] || die 'Previous database was not shut down cleanly'
    [[ -z $(find /legacy/db/data/pg_tblspc -type l -print -quit) ]] || die 'External tablespaces require a manual migration'
    if [[ ! -f .copying ]]; then
      [[ -z $(find db storage functions config -mindepth 1 -print -quit) ]] || die 'Unmarked destination is not empty'
      touch .copying
    fi
    echo 'Copying the previous Supabase installation. Original volumes stay read-only.'
    cp -a --reflink=auto /legacy/db/data/. db/
    cp -a --reflink=auto /old-config/. config/
    if [[ -d /legacy/storage ]]; then cp -a --reflink=auto /legacy/storage/. storage/; fi
    if [[ -d /legacy/functions ]]; then cp -a --reflink=auto /legacy/functions/. functions/; fi
    cmp /old-config/pgsodium_root.key config/pgsodium_root.key
    touch db/.umbrel-rotate
    printf '15\n' > .prepared.tmp
  else
    for directory in /legacy/db/data /legacy/storage db; do
      if [[ -d "$directory" && -n $(find "$directory" -mindepth 1 -print -quit) ]]; then
        die 'Missing PG_VERSION. Restore the complete database before starting'
      fi
    done
    [[ $major == 17 ]] || die 'Missing PostgreSQL 15 source'
    cp -a /etc/postgresql-custom/. config/
    cp -a /defaults/hello functions/
    printf '17\n' > .prepared.tmp
  fi
  if [[ ! -e functions/deno.jsonc ]]; then cp /defaults/deno.jsonc functions/; fi
  if [[ $major == 17 ]]; then chown -R postgres:postgres db config; fi
  chmod 0700 db config
  chown 1000:1000 snippets functions
  chmod 0755 snippets functions
  chmod 0755 storage
  chmod 0644 functions/deno.jsonc
  mv .prepared.tmp .prepared
fi
[[ $(cat .prepared) == "$major" ]] || die 'Database major does not match the selected image'
if [[ -f db/PG_VERSION ]]; then
  [[ $(cat db/PG_VERSION) == "$major" && -s db/global/pg_control ]] || die 'Database is incomplete or from a different major'
  [[ -s config/pgsodium_root.key ]] || die 'Missing database encryption key. Restore the complete data directory'
elif [[ $major == 15 || -e config/.started ]]; then
  die 'Missing previously initialized database'
fi
[[ -f config/supautils.conf ]] || die 'Missing PostgreSQL configuration'
