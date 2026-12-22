#include "LogParser.h"
#include <charconv>

LogEntry LogParser::parseLine(std::string_view line) {
    LogEntry entry;
    if (line.empty()) return entry;

    const auto firstSpace = line.find(' ');
    if (firstSpace == std::string_view::npos || firstSpace == 0) return entry;

    const auto firstQuote = line.find('"');
    if (firstQuote == std::string_view::npos) return entry;
    const auto secondQuote = line.find('"', firstQuote + 1);
    if (secondQuote == std::string_view::npos) return entry;

    const auto methodEnd = line.find(' ', firstQuote + 1);
    if (methodEnd == std::string_view::npos || methodEnd >= secondQuote || methodEnd == firstQuote + 1) return entry;

    const auto statusStart = secondQuote + 2;
    if (statusStart < line.size()) {
        const char* begin = line.data() + statusStart;
        const char* end = line.data() + line.size();
        const auto result = std::from_chars(begin, end, entry.status_code);
        const bool status_token_complete = result.ptr == end || *result.ptr == ' ';
        if (result.ec == std::errc{} && status_token_complete &&
            entry.status_code >= 100 && entry.status_code <= 599) {
            if (entry.status_code == 400 || entry.status_code == 401 || entry.status_code == 403 ||
                entry.status_code == 404 || entry.status_code == 429 || entry.status_code >= 500) {
                entry.ip.assign(line.data(), firstSpace);
            }
            entry.is_valid = true;
        }
    }

    return entry;
}
