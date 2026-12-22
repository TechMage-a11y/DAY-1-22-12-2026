#pragma once
#include "LogEntry.h"
#include <array>
#include <string>
#include <unordered_map>
#include <vector>

struct ThreatAlert {
    std::string ip;
    std::string type;
    int count;
};

class ThreatAnalyzer {
private:
    long long total_lines = 0;
    long long valid_lines = 0;
    long long invalid_lines = 0;

    struct IpErrorCounts {
        int authentication_errors = 0;
        int not_found_errors = 0;
        int bad_request_errors = 0;
        int rate_limit_errors = 0;
        int server_errors = 0;
    };

    std::array<int, 600> status_counts{};
    std::unordered_map<std::string, IpErrorCounts> ip_errors;

public:
    void processEntry(const LogEntry& entry);
    std::vector<ThreatAlert> detectThreats(
        int bruteForceThreshold = 50,
        int scanThreshold = 50,
        int suspiciousRequestThreshold = 50,
        int rateLimitThreshold = 50,
        int serverErrorThreshold = 50) const;
    std::string toJson(double elapsed_ms) const;
};
