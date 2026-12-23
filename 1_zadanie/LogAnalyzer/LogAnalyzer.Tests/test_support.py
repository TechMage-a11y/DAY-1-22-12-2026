import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
UI_DIR = TESTS_DIR.parent / "LogAnalyzer.UI"
sys.path.insert(0, str(UI_DIR))

from core_bridge import find_cpp_dll, run_cpp_analysis

SAMPLE_LOG = TESTS_DIR / "sample_logs" / "access.log"


def analyze_content(content: str) -> dict:
    with tempfile.TemporaryDirectory() as temp_dir:
        log_path = Path(temp_dir) / "test.log"
        log_path.write_text(content, encoding="utf-8")
        return run_cpp_analysis(log_path)


def make_log_line(status: str, ip: str = "192.0.2.1") -> str:
    return f'{ip} - - [21/Dec/2026:12:00:00 +0000] "GET / HTTP/1.1" {status} 128\n'
