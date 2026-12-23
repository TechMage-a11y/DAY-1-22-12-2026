import random
from datetime import datetime, timedelta
from pathlib import Path


def generate_logs(output_path: str | Path, total_lines: int = 500_000) -> None:
    if total_lines < 0:
        raise ValueError("total_lines не может быть отрицательным")

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    normal_ips = [f"192.168.1.{i}" for i in range(10, 150)]
    normal_urls = ["/", "/index.html", "/about", "/catalog", "/api/products", "/contact", "/static/main.css"]
    methods = ["GET", "GET", "GET", "POST"]

    bruteforce_ip = "10.0.0.99"
    scanner_ip = "45.33.22.11"
    rate_limited_ip = "203.0.113.20"
    malformed_request_ip = "203.0.113.30"
    server_error_ip = "203.0.113.40"
    scan_urls = ["/.env", "/wp-admin", "/backup.zip", "/config.php", "/phpMyAdmin", "/.git/config"]

    start_time = datetime(2026, 12, 21, 10, 0, 0)
    malformed_lines = (
        "CORRUPTED_LINE_WITHOUT_FORMAT\n",
        "192.168.1.50 - - [broken_date] INVALID_HTTP_BLOCK\n",
        "\n",
    )
    malformed_line_count = min(total_lines, len(malformed_lines))
    normal_line_count = total_lines - malformed_line_count

    with out_file.open("w", encoding="utf-8") as f:
        current_second = -1
        current_time = ""
        for i in range(normal_line_count):
            elapsed_seconds = i * 15 // 1000
            if elapsed_seconds != current_second:
                current_second = elapsed_seconds
                current_time = (start_time + timedelta(seconds=elapsed_seconds)).strftime("%d/%b/%Y:%H:%M:%S +0000")

            if i % 250 == 0:
                line = f'{bruteforce_ip} - - [{current_time}] "POST /admin/login HTTP/1.1" 401 512\n'
            elif i % 300 == 0:
                url = random.choice(scan_urls)
                line = f'{scanner_ip} - - [{current_time}] "GET {url} HTTP/1.1" 404 284\n'
            elif i % 400 == 1:
                line = f'{rate_limited_ip} - - [{current_time}] "GET /api/items HTTP/1.1" 429 128\n'
            elif i % 450 == 2:
                line = f'{malformed_request_ip} - - [{current_time}] "GET /api/items?bad=% HTTP/1.1" 400 128\n'
            elif i % 500 == 3:
                line = f'{server_error_ip} - - [{current_time}] "GET /api/items HTTP/1.1" 503 128\n'
            else:
                ip = random.choice(normal_ips)
                method = random.choice(methods)
                url = random.choice(normal_urls)
                status = random.choices([200, 201, 304, 404, 500], weights=[85, 5, 5, 0.2, 0.5])[0]
                size = random.randint(200, 15000)
                line = f'{ip} - - [{current_time}] "{method} {url} HTTP/1.1" {status} {size}\n'

            f.write(line)

        f.writelines(malformed_lines[:malformed_line_count])

    print(f"[OK] Сгенерировано {total_lines} строк в файл: {out_file}")

if __name__ == "__main__":
    default_path = Path(__file__).resolve().parent / "sample_logs" / "access.log"
    generate_logs(str(default_path), total_lines=500_000)