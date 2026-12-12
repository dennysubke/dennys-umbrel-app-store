#!/bin/sh
set -eu
umask 077
unset TS3SERVER_LICENSE
until [ -f /setup/accepted-3.13.9 ]; do sleep 2; done

# Both builds use the same SQLite database and file tree. Run the server
# directly to avoid root-owned files, and keep the query secret off argv.
if [ -x /usr/bin/box64 ]; then
  root=/teamspeak
  export BOX64_LD_LIBRARY_PATH="$root" BOX64_DYNACACHE=0 BOX64_NOBANNER=1
  set -- /usr/bin/box64 "$root/ts3server"
else
  root=/opt/ts3server
  set -- "$root/ts3server"
fi

cat > /tmp/server.ini <<INI
dbplugin=ts3db_sqlite3
dbsqlpath=$root/sql/
dbsqlcreatepath=create_sqlite
serverquerydocs_path=$root/serverquerydocs/
query_protocols=raw
query_ip=127.0.0.1
query_port=10011
serveradmin_password=${TS_QUERY_PASSWORD:?Missing ServerQuery secret}
create_default_virtualserver=0
default_voice_port=9990
voice_ip=0.0.0.0
filetransfer_port=30034
filetransfer_ip=0.0.0.0
logquerycommands=0
logpath=logs
INI
unset TS_QUERY_PASSWORD
export TS3SERVER_LICENSE=accept
# First-boot stdout may contain credentials. TeamSpeak keeps its own logs.
exec "$@" inifile=/tmp/server.ini >/dev/null
