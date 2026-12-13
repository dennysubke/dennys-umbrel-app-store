#!/usr/bin/env python3
"""Apply narrowly scoped, fail-closed container networking changes to 4.5.0."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
target = root / "src/application/setups/server/server_setup.cpp"
source = target.read_text()
needle = '''\t\tpc->onLocalCandidate([wself = std::weak_ptr(self), external_id](const rtc::Candidate& candidate) {
\t\t\tif (auto self = wself.lock()) {
\t\t\t\tnlohmann::json message = {{"id", external_id},
\t\t\t\t{"type", "candidate"},
\t\t\t\t{"candidate", std::string(candidate)},
\t\t\t\t{"mid", candidate.mid()}};

\t\t\t\tself->answer_json(message.dump());
\t\t\t}
\t\t});'''
replacement = needle.replace(
    '\t\t\t\tself->answer_json(message.dump());',
    '''\t\t\t\tself->answer_json(message.dump());
\t\t\t\tconst auto published = hypersomnia_container_candidate(std::string(candidate));
\t\t\t\tif (!published.empty()) {
\t\t\t\t\tmessage["candidate"] = published;
\t\t\t\t\tself->answer_json(message.dump());
\t\t\t\t}''',
)
if source.count(needle) != 1:
    raise SystemExit("The upstream ICE candidate callback changed; review the patch.")
source = source.replace(needle, replacement)
needle = '''std::vector<rtc::IceServer> get_ice_servers() {
\tstd::vector<rtc::IceServer> out;'''
replacement = needle + '''
\t// Private LAN mode has its own signaling and direct published UDP port.
\tif (const char* local = std::getenv("HYPERSOMNIA_LOCAL_NETWORK"); local != nullptr && std::string(local) == "on") {
\t\treturn out;
\t}'''
if source.count(needle) != 1:
    raise SystemExit("The upstream ICE server configuration changed; review the patch.")
source = source.replace(needle, replacement)
needle = '''void server_setup::resolve_internal_address_if_its_time() {
\tif (valid_and_is_ready(future_internal_address)) {'''
replacement = '''void server_setup::resolve_internal_address_if_its_time() {
\t// With an explicitly published host address no external routing probe is needed.
\tif (const char* advertised = std::getenv("HYPERSOMNIA_ADVERTISE_ADDRESS"); advertised != nullptr && *advertised != '\\0') {
\t\tif (!internal_address.has_value()) {
\t\t\tif (auto address = ::find_netcode_addr(advertised)) {
\t\t\t\tif (auto socket = find_underlying_socket()) {
\t\t\t\t\taddress->port = socket->address.port;
\t\t\t\t}
\t\t\t\tinternal_address = address;
\t\t\t\trequest_immediate_heartbeat();
\t\t\t}
\t\t}
\t\treturn;
\t}
\tif (valid_and_is_ready(future_internal_address)) {'''
if source.count(needle) != 1:
    raise SystemExit("The upstream internal-address probe changed; review the patch.")
source = '#include "umbrel_ice_candidate.h"\n' + source.replace(needle, replacement)
target.write_text(source)
shutil.copyfile(Path(__file__).with_name("umbrel_ice_candidate.h"), target.with_name("umbrel_ice_candidate.h"))
env_target = root / "src/application/main/environment_variables.cpp"
env_source = env_target.read_text()
needle = '''\tconst auto variables_read_elsewhere = std::array {
\t\t"HYPERSOMNIA_CONFIG",
\t\t"HYPERSOMNIA_SERVER_PRIVATE_KEY"
\t};'''
replacement = '''\tconst auto variables_read_elsewhere = std::array {
\t\t"HYPERSOMNIA_CONFIG",
\t\t"HYPERSOMNIA_SERVER_PRIVATE_KEY",
\t\t"HYPERSOMNIA_ADVERTISE_ADDRESS",
\t\t"HYPERSOMNIA_ADVERTISE_PORT",
\t\t"HYPERSOMNIA_LOCAL_NETWORK",
\t\t"HYPERSOMNIA_PRIVATE_MASTER",
\t\t"HYPERSOMNIA_DATA_DIR"
\t};'''
if env_source.count(needle) != 1:
    raise SystemExit("The upstream known-variable list changed; review the patch.")
env_target.write_text(env_source.replace(needle, replacement))
cmake_target = root / "CMakeLists.txt"
cmake_source = cmake_target.read_text()
needle = '\t\tCOMMENT "Generating version files..."\n\t)'
replacement = '\t\tCOMMENT "Generating version files..."\n\t\tWORKING_DIRECTORY ${PROJECT_SOURCE_DIR}\n\t)'
if cmake_source.count(needle) != 1:
    raise SystemExit("The upstream version-generator command changed; review its working directory.")
cmake_target.write_text(cmake_source.replace(needle, replacement))
print("Applied container networking/environment patches and fixed the version-generator working directory.")
