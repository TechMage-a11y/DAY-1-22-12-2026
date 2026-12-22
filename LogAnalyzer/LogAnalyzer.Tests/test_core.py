import pytest

from log_generator import generate_logs

from test_support import analyze_content, make_log_line, run_cpp_analysis


def test_empty_and_malformed_logs():
    empty = analyze_content("")
    assert empty["total_lines"] == empty["valid_lines"] == 0
    assert empty["threats"] == []

    content = (
        '192.168.0.1 - - [21/Dec/2026:12:00:00 +0000] "GET /home HTTP/1.1" 200 1024\n'
        "BROKEN_STRING_12345\n"
        '10.0.0.5 - - "BAD_STATUS" 999 0\n'
    )
    malformed = analyze_content(content)
    assert (malformed["total_lines"], malformed["valid_lines"], malformed["invalid_lines"]) == (3, 1, 2)

    statuses = analyze_content("".join(make_log_line(code) for code in ("100", "599", "099", "600", "200oops", "404x")))
    assert statuses["valid_lines"] == 2
    assert statuses["invalid_lines"] == 4
    assert statuses["status_codes"] == {"100": 1, "599": 1}


def test_bruteforce_detection():
    content = "".join(
        f'172.16.0.88 - - [21/Dec/2026:12:01:{i:02d} +0000] "POST /login HTTP/1.1" 401 300\n'
        for i in range(60)
    )
    assert analyze_content(content)["threats"] == [{
        "ip": "172.16.0.88",
        "type": "Атака перебором паролей / Brute-Force (ошибки 401/403)",
        "count": 60,
    }]


def test_dirscan_detection():
    content = "".join(
        f'45.33.22.11 - - [21/Dec/2026:12:02:{i:02d} +0000] "GET /.env HTTP/1.1" 404 210\n'
        for i in range(55)
    )
    assert analyze_content(content)["threats"] == [{
        "ip": "45.33.22.11",
        "type": "Сканирование скрытых директорий / DirScan (ошибки 404)",
        "count": 55,
    }]


def test_normal_traffic_no_false_positives():
    normal = '192.168.1.10 - - [21/Dec/2026:12:03:00 +0000] "GET /index.html HTTP/1.1" 200 1500\n'
    missing = '192.168.1.10 - - [21/Dec/2026:12:03:05 +0000] "GET /missing.png HTTP/1.1" 404 200\n'
    result = analyze_content(normal * 100 + missing * 10)
    assert result["valid_lines"] == 110
    assert result["threats"] == []


def test_threat_thresholds_and_ip_isolation():
    auth_lines = make_log_line("401", "198.51.100.8") * 25 + make_log_line("403", "198.51.100.8") * 25
    assert analyze_content(auth_lines)["threats"] == [{
        "ip": "198.51.100.8",
        "type": "Атака перебором паролей / Brute-Force (ошибки 401/403)",
        "count": 50,
    }]

    below_threshold = analyze_content(make_log_line("401", "198.51.100.9") * 49)
    assert below_threshold["threats"] == []

    dirscan = analyze_content(make_log_line("404", "203.0.113.7") * 50)
    assert dirscan["threats"] == [{
        "ip": "203.0.113.7",
        "type": "Сканирование скрытых директорий / DirScan (ошибки 404)",
        "count": 50,
    }]

    split_ips = make_log_line("401", "198.51.100.10") * 25 + make_log_line("401", "198.51.100.11") * 25
    assert analyze_content(split_ips)["threats"] == []


@pytest.mark.parametrize("content, ip, threat_type", [
    (make_log_line("400", "198.51.100.20") * 50, "198.51.100.20", "Подозрительная серия некорректных запросов (HTTP 400)"),
    (make_log_line("429", "198.51.100.21") * 50, "198.51.100.21", "Частое превышение лимита запросов (HTTP 429)"),
    (
        make_log_line("500", "198.51.100.22") * 25 + make_log_line("503", "198.51.100.22") * 25,
        "198.51.100.22",
        "Аномальный всплеск ошибок сервера (HTTP 5xx)",
    ),
], ids=["HTTP 400", "HTTP 429", "HTTP 5xx"])
def test_repeated_http_error_alerts(content, ip, threat_type):
    assert analyze_content(content)["threats"] == [{"ip": ip, "type": threat_type, "count": 50}]


def test_generator_boundaries_and_threat_patterns(tmp_path):
    output = tmp_path / "generated.log"
    for expected in range(4):
        generate_logs(output, total_lines=expected)
        assert len(output.read_text(encoding="utf-8").splitlines()) == expected

    with pytest.raises(ValueError, match="не может быть отрицательным"):
        generate_logs(output, total_lines=-1)

    generate_logs(output, total_lines=25_000)
    contents = output.read_text(encoding="utf-8")
    result = run_cpp_analysis(output)

    for status in ("400", "429", "503"):
        assert contents.count(f" {status} ") >= 50, f"Недостаточно строк HTTP {status} для детектора"

    assert {threat["type"] for threat in result["threats"]} == {
        "Атака перебором паролей / Brute-Force (ошибки 401/403)",
        "Сканирование скрытых директорий / DirScan (ошибки 404)",
        "Подозрительная серия некорректных запросов (HTTP 400)",
        "Частое превышение лимита запросов (HTTP 429)",
        "Аномальный всплеск ошибок сервера (HTTP 5xx)",
    }
