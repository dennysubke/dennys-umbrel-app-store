// Exercise the real pinned netcode handshake with its built-in packet simulator.
// This isolates clock initialization; the separate browser CI tests real LAN UDP.
// Compile with the pinned yojimbo/netcode and libsodium include paths and -lsodium.
#include <cassert>
#include <cstdio>
#include <cstring>

#ifdef NDEBUG
#error "This regression test requires assertions to be enabled."
#endif

// netcode is C11; make its compile-time assertion spelling valid in this C++ test.
#define _Static_assert static_assert
#include "netcode.c"
#undef _Static_assert

static constexpr double ready_time = 20.0;

static int delayed_handshake(bool synchronized, bool answer) {
    auto* simulator = netcode_network_simulator_create(nullptr, nullptr, nullptr);
    assert(simulator);

    uint8_t server_public[NETCODE_PUBLIC_KEY_BYTES];
    uint8_t server_secret[NETCODE_SECRET_KEY_BYTES];
    uint8_t session_public[NETCODE_PUBLIC_KEY_BYTES];
    uint8_t session_secret[NETCODE_SECRET_KEY_BYTES];
    assert(crypto_sign_keypair(server_public, server_secret) == 0);
    assert(crypto_sign_keypair(session_public, session_secret) == 0);

    netcode_client_config_t client_config;
    netcode_default_client_config(&client_config);
    client_config.protocol_id = 0x48533435;
    client_config.timeout_seconds = -1;
    client_config.network_simulator = simulator;
    assert(client_config.connect_timeout_seconds == 5);

    // Yojimbo creates netcode at GetTime() when Connect is called. The old
    // adapter retained construction time, even after 20 seconds of startup.
    double game_time = synchronized ? ready_time : 0.0;
    auto* client = netcode_client_create("127.0.0.1:50000", &client_config, game_time);
    assert(client);

    netcode_server_config_t server_config;
    netcode_default_server_config(&server_config);
    server_config.protocol_id = client_config.protocol_id;
    server_config.timeout_seconds = -1;
    server_config.network_simulator = simulator;
    std::memcpy(server_config.private_key, server_secret, sizeof(server_secret));
    auto* server = netcode_server_create("127.0.0.1:40000", &server_config, ready_time);
    assert(server);
    netcode_server_start(server, 2);

    netcode_address_t address;
    assert(netcode_parse_address("127.0.0.1:40000", &address) == NETCODE_OK);
    netcode_client_connect(client, 1, &address, server_public, session_secret, nullptr);

    // Queue the request, then the server's signed challenge, before the next
    // client frame catches up to wall-clock time, as in the failing browser.
    netcode_network_simulator_update(simulator, ready_time);
    netcode_client_update(client, game_time);
    netcode_network_simulator_update(simulator, ready_time + 0.01);
    if (answer) netcode_server_update(server, ready_time + 0.01);
    netcode_network_simulator_update(simulator, ready_time + 0.02);
    game_time = ready_time + 0.02;
    netcode_client_update(client, game_time);

    if (!synchronized && answer) {
        assert(netcode_client_state(client) == NETCODE_CLIENT_STATE_CONNECTION_RESPONSE_TIMED_OUT);
    }
    if (synchronized && !answer) {
        assert(netcode_client_state(client) == NETCODE_CLIENT_STATE_SENDING_CONNECTION_REQUEST);
        netcode_client_update(client, ready_time + 4.99);
        assert(netcode_client_state(client) == NETCODE_CLIENT_STATE_SENDING_CONNECTION_REQUEST);
        netcode_client_update(client, ready_time + 5.01);
        assert(netcode_client_state(client) == NETCODE_CLIENT_STATE_CONNECTION_REQUEST_TIMED_OUT);
    }

    if (synchronized && answer) {
        for (int step = 3; step < 100; ++step) {
            game_time = ready_time + step * 0.01;
            netcode_network_simulator_update(simulator, game_time);
            netcode_server_update(server, game_time);
            netcode_client_update(client, game_time);
            if (netcode_client_state(client) == NETCODE_CLIENT_STATE_CONNECTED) break;
        }
        assert(netcode_client_state(client) == NETCODE_CLIENT_STATE_CONNECTED);
        assert(netcode_server_num_connected_clients(server) == 1);
    }

    const int result = netcode_client_state(client);
    netcode_client_destroy(client);
    netcode_server_destroy(server);
    netcode_network_simulator_destroy(simulator);
    return result;
}

int main() {
    assert(netcode_init() == NETCODE_OK);
    netcode_log_level(NETCODE_LOG_LEVEL_NONE);
    assert(delayed_handshake(false, true) == NETCODE_CLIENT_STATE_CONNECTION_RESPONSE_TIMED_OUT);
    assert(delayed_handshake(true, true) == NETCODE_CLIENT_STATE_CONNECTED);
    assert(delayed_handshake(true, false) == NETCODE_CLIENT_STATE_CONNECTION_REQUEST_TIMED_OUT);
    netcode_term();
    std::puts("PASS: stale startup clock reproduces the failure; synchronized clocks connect; the five-second timeout remains enforced.");
}
