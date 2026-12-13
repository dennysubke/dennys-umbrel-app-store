#!/usr/bin/env python3
"""Start the source-built game or private signaling service as an unprivileged user."""
import ipaddress
import json
import os
from pathlib import Path
import sys

mode = sys.argv[1] if len(sys.argv) > 1 else "server"
extra = sys.argv[2:]
binary = "/opt/hypersomnia/Hypersomnia"
data = Path(os.environ.get("HYPERSOMNIA_DATA_DIR", "/data"))
for path in [data / "user/conf.d", data / "logs", data / "cache"]:
    path.mkdir(parents=True, exist_ok=True)

# A writable application config file survives upgrades and can be edited by users.
defaults = data / "user/conf.d/10-server.json"
if mode == "server" and not defaults.exists():
    defaults.write_text(json.dumps({
        "server_start": {"slots": 16},
        "server": {
            "server_name": "Hypersomnia on Umbrel",
            "map_cycle": ["de_cyberaqua", "de_silo", "fy_minilab"],
            "map_cycle_random": True,
            "bots": True,
            "bot_difficulty": "PROGRESSIVE",
            "bot_quota": [6],
        },
    }, indent=2) + "\n")

# Transport settings are applied last so old preferences cannot accidentally
# advertise the server globally or silently change its published Docker ports.
base = {
    "self_update": {"update_on_launch": False},
    "server": {"daily_autoupdate": False},
    "identity_broker_url": "",
}
if mode == "server":
    address = os.environ.get("HYPERSOMNIA_ADVERTISE_ADDRESS", "")
    if address:
        parsed = ipaddress.ip_address(address)
        if not isinstance(parsed, ipaddress.IPv4Address) or parsed.is_unspecified or parsed.is_multicast:
            raise SystemExit("HYPERSOMNIA_ADVERTISE_ADDRESS must be the host's reachable IPv4 address.")
    port = int(os.environ.get("HYPERSOMNIA_ADVERTISE_PORT", "27016"))
    if not 1024 <= port <= 65535:
        raise SystemExit("HYPERSOMNIA_ADVERTISE_PORT must be 1024–65535.")
    base["server_start"] = {"ip": "0.0.0.0", "port": 8412}
    base["server"].update({
        "notified_server_list": os.environ.get("HYPERSOMNIA_PRIVATE_MASTER", "master:8430"),
        "allow_webrtc_clients": True,
        "webrtc_udp_mux": True,
        "webrtc_port_range_begin": port,
        "webrtc_port_range_end": port,
        "external_arena_files_provider": "",
        "suppress_new_community_server_webhook": True,
        # Upstream disables its shared UDP port in NAT-traversal mode. Docker
        # publishes our fixed port directly, and the extra candidate names it.
        "is_behind_nat": False,
    })
    args = ["--dedicated-server"]
elif mode == "master":
    base["masterserver"] = {
        "ip": "0.0.0.0",
        "first_udp_command_port": 8430,
        "num_udp_command_ports": 1,
        "server_list_port": 8420,
        "fallback_http_server_list_port": 0,
        "signalling_server_bind_address": "0.0.0.0",
        "signalling_server_port": 8000,
        "report_rtc_errors_to_webhook": False,
        "max_servers": 16,
        "max_web_peers": 128,
    }
    args = ["--masterserver"]
elif mode == "exec":
    args = []
else:
    raise SystemExit("Usage: hypersomnia-launch server|master|exec [Hypersomnia options]")

config = Path("/tmp/hypersomnia-container.json")
config.write_text(json.dumps(base))
os.execv(binary, [binary, "--appdata-dir", str(data), "--no-update-on-launch",
                 "--no-open-logs", "--as-service", "--apply-config", str(config),
                 *args, *extra])
