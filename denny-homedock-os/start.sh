#!/bin/sh
set -eu
umask 077
cd /homedock
mkdir -p "$HOME" /DATA/HomeDock/AppData /DATA/HomeDock/AppFolders

# A host reboot can start both containers without Compose dependency ordering.
until docker info >/dev/null 2>&1; do sleep 2; done

# Keep the upstream account wizard and let HomeDock manage its own settings.
# Only the internal listener and proxy mode are fixed by the Umbrel gateway.
python - <<'PY'
import configparser
from pathlib import Path
from pymodules.hd_FunctionsConfig import check_and_generate_config, write_config

path = Path("homedock_server.conf")
fresh = not path.exists()
check_and_generate_config()
settings = configparser.ConfigParser()
settings.read(path)
section = settings["Config"]
if fresh:
    section["local_dns"] = "False"
    section["disable_usage_data"] = "True"
if fresh or section.get("run_port") != "8080" or not section.getboolean("reverse_proxy", False):
    section["run_port"] = "8080"
    section["reverse_proxy"] = "True"
    write_config(settings, str(path))
PY
exec python homedock.py
