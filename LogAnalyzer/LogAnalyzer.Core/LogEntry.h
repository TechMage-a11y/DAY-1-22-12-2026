#pragma once
#include <string>

struct LogEntry {
    std::string ip;
    int status_code = 0;
    bool is_valid = false;
};
