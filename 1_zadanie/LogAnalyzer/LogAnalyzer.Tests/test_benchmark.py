from py_benchmark import run_python_benchmark


def test_python_benchmark_counts_valid_and_invalid_lines(tmp_path):
    log_path = tmp_path / "benchmark.log"
    log_path.write_text(
        '192.0.2.1 - - [21/Dec/2026:12:00:00 +0000] "GET / HTTP/1.1" 200 128\n'
        "malformed line\n"
        '192.0.2.2 - - [21/Dec/2026:12:00:00 +0000] "GET / HTTP/1.1" 600 128\n'
        "\n",
        encoding="utf-8",
    )

    result = run_python_benchmark(str(log_path))

    assert result["total_lines"] == 4
    assert result["valid_lines"] == 1
    assert result["elapsed_ms"] >= 0
