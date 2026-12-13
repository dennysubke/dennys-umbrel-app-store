#include "umbrel_ice_candidate.h"
#include <cassert>
#include <iostream>

int main() {
    const std::string host = "candidate:1 1 UDP 2122317823 172.20.0.4 27016 typ host";
    unsetenv("HYPERSOMNIA_ADVERTISE_ADDRESS");
    unsetenv("HYPERSOMNIA_ADVERTISE_PORT");
    assert(hypersomnia_container_candidate(host).empty());
    setenv("HYPERSOMNIA_ADVERTISE_ADDRESS", "192.168.10.20", 1);
    setenv("HYPERSOMNIA_ADVERTISE_PORT", "27016", 1);
    const std::string published = "candidate:1 1 UDP 2122317823 192.168.10.20 27016 typ host";
    assert(hypersomnia_container_candidate(host) == published);
    assert(hypersomnia_container_candidate(published).empty());
    assert(hypersomnia_container_candidate("candidate:2 1 UDP 123 203.0.113.5 27016 typ srflx raddr 172.20.0.4 rport 27016").empty());
    assert(hypersomnia_container_candidate("candidate:3 1 TCP 123 172.20.0.4 9 typ host tcptype passive").empty());
    assert(hypersomnia_container_candidate("candidate:4 2 UDP 123 172.20.0.4 27016 typ host").empty());
    assert(hypersomnia_container_candidate("invalid").empty());
    assert(hypersomnia_container_candidate("candidate:5 1 udp 123 172.20.0.4 27016 typ host generation 0") ==
           "candidate:5 1 udp 123 192.168.10.20 27016 typ host generation 0");
    std::cout << "Published ICE candidate tests passed.\n";
}
