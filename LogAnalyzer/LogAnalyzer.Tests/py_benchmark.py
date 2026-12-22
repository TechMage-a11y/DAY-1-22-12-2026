import time


def run_python_benchmark(log_file_path: str) -> dict:
    start_time = time.perf_counter()

    total_lines = 0
    valid_lines = 0

    with open(log_file_path, "r", encoding="utf-8", errors="ignore") as log_file:
        for line in log_file:
            total_lines += 1
            line = line.strip()
            if not line:
                continue

            first_space = line.find(" ")
            first_quote = line.find('"')
            second_quote = line.find('"', first_quote + 1)

            if first_space == -1 or first_quote == -1 or second_quote == -1:
                continue

            rest = line[second_quote + 2:].split()
            if rest and rest[0].isdigit():
                code = int(rest[0])
                if 100 <= code <= 599:
                    valid_lines += 1

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    return {
        "elapsed_ms": elapsed_ms,
        "total_lines": total_lines,
        "valid_lines": valid_lines
    }
