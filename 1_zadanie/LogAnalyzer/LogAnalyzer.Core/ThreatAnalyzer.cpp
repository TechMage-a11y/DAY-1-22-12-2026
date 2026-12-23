#include "ThreatAnalyzer.h"
#include <format>
#include <iterator>

void ThreatAnalyzer::processEntry(const LogEntry& entry) {
    ++total_lines;
    if (!entry.is_valid) {
        ++invalid_lines;
        return;
    }

    ++valid_lines;
    if (entry.status_code >= 100 && entry.status_code <= 599) {
        ++status_counts[entry.status_code];
    }

    switch (entry.status_code) {
    case 401:
    case 403:
        ++ip_errors[entry.ip].authentication_errors;
        break;
    case 404:
        ++ip_errors[entry.ip].not_found_errors;
        break;
    case 400:
        ++ip_errors[entry.ip].bad_request_errors;
        break;
    case 429:
        ++ip_errors[entry.ip].rate_limit_errors;
        break;
    default:
        if (entry.status_code >= 500) {
            ++ip_errors[entry.ip].server_errors;
        }
        break;
    }
}

std::vector<ThreatAlert> ThreatAnalyzer::detectThreats(
    int bruteForceThreshold,
    int scanThreshold,
    int suspiciousRequestThreshold,
    int rateLimitThreshold,
    int serverErrorThreshold) const {
    std::vector<ThreatAlert> alerts;

    for (const auto& [ip, errors] : ip_errors) {
        if (errors.authentication_errors >= bruteForceThreshold) {
            alerts.push_back({ ip, "Атака перебором паролей / Brute-Force (ошибки 401/403)", errors.authentication_errors });
        }
    }

    for (const auto& [ip, errors] : ip_errors) {
        if (errors.not_found_errors >= scanThreshold) {
            alerts.push_back({ ip, "Сканирование скрытых директорий / DirScan (ошибки 404)", errors.not_found_errors });
        }
    }

    for (const auto& [ip, errors] : ip_errors) {
        if (errors.bad_request_errors >= suspiciousRequestThreshold) {
            alerts.push_back({ ip, "Подозрительная серия некорректных запросов (HTTP 400)", errors.bad_request_errors });
        }
        if (errors.rate_limit_errors >= rateLimitThreshold) {
            alerts.push_back({ ip, "Частое превышение лимита запросов (HTTP 429)", errors.rate_limit_errors });
        }
        if (errors.server_errors >= serverErrorThreshold) {
            alerts.push_back({ ip, "Аномальный всплеск ошибок сервера (HTTP 5xx)", errors.server_errors });
        }
    }

    return alerts;
}

std::string ThreatAnalyzer::toJson(double elapsed_ms) const {
    std::string json = std::format(
        "{{\n  \"elapsed_ms\": {:g},\n  \"total_lines\": {},\n  \"valid_lines\": {},\n  \"invalid_lines\": {},\n  \"status_codes\": {{",
        elapsed_ms, total_lines, valid_lines, invalid_lines);

    bool first = true;
    for (int status_code = 100; status_code <= 599; ++status_code) {
        const auto count = status_counts[status_code];
        if (count == 0) continue;
        std::format_to(std::back_inserter(json), "{}\"{}\": {}", first ? "" : ", ", status_code, count);
        first = false;
    }
    json += "},\n  \"threats\": [\n";

    const auto threats = detectThreats();
    for (size_t i = 0; i < threats.size(); ++i) {
        std::format_to(std::back_inserter(json), "    {{\"ip\": \"{}\", \"type\": \"{}\", \"count\": {}}}{}\n",
            threats[i].ip, threats[i].type, threats[i].count, i + 1 < threats.size() ? "," : "");
    }

    json += "  ]\n}";
    return json;
}
