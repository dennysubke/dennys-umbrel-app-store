#pragma once
#include <cstdlib>
#include <sstream>
#include <string>
#include <vector>

// Docker bridge host candidates contain container addresses which LAN clients cannot
// route to. Add the explicitly configured published address without removing the
// original candidates. UDP must be published 1:1, and the server uses ICE UDP muxing.
inline std::string hypersomnia_container_candidate(const std::string& original) {
    const char* address = std::getenv("HYPERSOMNIA_ADVERTISE_ADDRESS");
    const char* port = std::getenv("HYPERSOMNIA_ADVERTISE_PORT");
    if (address == nullptr || *address == '\0' || port == nullptr || *port == '\0') {
        return {};
    }
    std::istringstream input(original);
    std::vector<std::string> parts;
    for (std::string word; input >> word;) {
        parts.push_back(word);
    }
    if (parts.size() < 8 || parts[1] != "1" ||
        (parts[2] != "UDP" && parts[2] != "udp") ||
        parts[6] != "typ" || parts[7] != "host") {
        return {};
    }
    if (parts[4] == address && parts[5] == port) {
        return {};
    }
    parts[4] = address;
    parts[5] = port;
    std::string result;
    for (const auto& word : parts) {
        if (!result.empty()) result += ' ';
        result += word;
    }
    return result;
}
