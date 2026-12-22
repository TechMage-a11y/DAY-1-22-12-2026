#pragma once
#include "LogEntry.h"
#include <string_view>

class LogParser {
public:
    static LogEntry parseLine(std::string_view line);
};
