#include <chrono>
#include <cstring>
#include <exception>
#include <fstream>
#include <new>
#include <string>
#include <string_view>
#include <vector>
#include "LogParser.h"
#include "ThreatAnalyzer.h"

#ifdef _WIN32
#define EXPORT_FUNC extern "C" __declspec(dllexport)
#else
#define EXPORT_FUNC extern "C"
#endif

namespace {
char* copyResult(std::string_view result) noexcept {
    auto buffer = new (std::nothrow) char[result.size() + 1];
    if (!buffer) return nullptr;

    std::memcpy(buffer, result.data(), result.size());
    buffer[result.size()] = '\0';
    return buffer;
}

std::string analyzeLogFile(const char* filePath) {
    if (!filePath) {
        return R"({"error":"Не указан путь к файлу логов"})";
    }

    std::vector<char> io_buffer(1024 * 1024);
    std::ifstream file;
    file.rdbuf()->pubsetbuf(io_buffer.data(), static_cast<std::streamsize>(io_buffer.size()));
    file.open(filePath, std::ios::in | std::ios::binary);
    if (!file.is_open()) {
        return R"({"error":"Не удалось открыть файл логов"})";
    }

    const auto start = std::chrono::steady_clock::now();
    ThreatAnalyzer analyzer;
    std::string line;
    line.reserve(512);

    while (std::getline(file, line)) {
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        analyzer.processEntry(LogParser::parseLine(line));
    }

    const auto elapsed = std::chrono::steady_clock::now() - start;
    return analyzer.toJson(std::chrono::duration<double, std::milli>(elapsed).count());
}
}

EXPORT_FUNC char* analyze_log_file(const char* filePath) noexcept {
    try {
        return copyResult(analyzeLogFile(filePath));
    } catch (...) {
        return copyResult(R"({"error":"Ошибка анализа логов"})");
    }
}

EXPORT_FUNC void free_analysis_result(char* result) noexcept {
    delete[] result;
}
