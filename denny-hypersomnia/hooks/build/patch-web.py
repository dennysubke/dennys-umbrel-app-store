#!/usr/bin/env python3
"""Fix the pre-connect clock in the exact Hypersomnia 4.5.0 browser source.

The immutable input is upstream commit
6388105856a7d93d1b322f137c3a8a65bea76277. Validate every complete input file
and every replacement before writing anything; a changed upstream needs review.
"""

import hashlib
from pathlib import Path
import sys


EXPECTED = {
    "CMakeLists.txt": "8c5eac99f5edc5f1f67c28b127474313f6b9c95beb840e25d350fc34c2460ea5",
    "src/application/network/client_adapter.h": "b80de4adc216bd4531d3a47ae79cf696e9d6ed4f71a3e2bfa0cb24718a5c20f4",
    "src/application/network/network_adapters.cpp": "e7f8568f599ca1a4790f59c7a4857b5ff357d3e67259c2ee3ca285817f1798b9",
    "src/application/setups/client/client_setup.cpp": "0059a3710c12cb12b463b4599c96135261c69decce060d025bd292e3faf816dc",
}


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: patch-web.py /path/to/unmodified/Hypersomnia-4.5.0")
    root = Path(sys.argv[1])
    sources = {}
    for relative, expected in EXPECTED.items():
        data = (root / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit(f"Unexpected upstream 4.5.0 source: {relative}; review the browser patch.")
        sources[relative] = data.decode("utf-8")

    def replace(relative, before, after):
        if sources[relative].count(before) != 1:
            raise SystemExit(f"The upstream browser patch anchor changed in {relative}; review it.")
        sources[relative] = sources[relative].replace(before, after)

    replace(
        "src/application/network/client_adapter.h",
        "\tresolve_address_result connect(const client_connect_string&, const client_connect_identity&);",
        "\t// Synchronize the caller's game clock when the actual handshake begins.\n"
        "\tresolve_address_result connect(const client_connect_string&, const client_connect_identity&, net_time_t& connection_time);",
    )
    replace(
        "src/application/network/network_adapters.cpp",
        "resolve_address_result client_adapter::connect(const client_connect_string& str, const client_connect_identity& identity) {",
        "resolve_address_result client_adapter::connect(const client_connect_string& str, const client_connect_identity& identity, net_time_t& connection_time) {",
    )
    replace(
        "src/application/network/network_adapters.cpp",
        "\tconst auto num_addresses = use_webrtc ? 1 : 2;\n\n\tclient.Connect(",
        "\tconst auto num_addresses = use_webrtc ? 1 : 2;\n\n"
        "\t/*\n"
        "\t\tAtlas initialization and WebRTC negotiation may take longer than the\n"
        "\t\tfive-second netcode handshake. They must not consume its deadline.\n"
        "\t\tThe game clock and Yojimbo must start from the same current time.\n"
        "\t\tNo netcode connection exists yet, so this does not receive or dispatch\n"
        "\t\tapplication messages. Keep the normal handshake timeout unchanged.\n"
        "\t*/\n\n"
        "\tconnection_time = augs::high_precision_secs();\n"
        "\tclient.AdvanceTime(connection_time);\n\n"
        "\tclient.Connect(",
    )
    replace(
        "src/application/setups/client/client_setup.cpp",
        "\tconst auto resolution = adapter->connect(connect_string, connect_identity);",
        "\tconst auto resolution = adapter->connect(connect_string, connect_identity, client_time);",
    )
    replace(
        "CMakeLists.txt",
        '\t\tCOMMENT "Generating version files..."\n\t)',
        '\t\tCOMMENT "Generating version files..."\n\t\tWORKING_DIRECTORY ${PROJECT_SOURCE_DIR}\n\t)',
    )

    for relative, source in sources.items():
        (root / relative).write_text(source, encoding="utf-8")
    print("Synchronized game/Yojimbo clocks at connect and fixed the version-generator working directory.")


if __name__ == "__main__":
    main()
