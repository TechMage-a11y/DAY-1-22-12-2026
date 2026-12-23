import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from streamlit.testing.v1 import AppTest

from test_support import TESTS_DIR, UI_DIR, make_log_line


def test_ui_renders_without_analysis():
    app = AppTest.from_file(str(UI_DIR / "app.py")).run(timeout=15)
    assert not app.exception
    assert not app.error, [message.value for message in app.error]
    assert app.title[0].value == "Анализ логов"
    assert app.button[0].label == "Анализировать"


def test_ui_reports_missing_file():
    app = AppTest.from_file(str(UI_DIR / "app.py")).run(timeout=15)
    app.text_input[0].set_value(str(TESTS_DIR / "missing-ui-test.log"))
    app.button[0].click().run(timeout=15)
    assert not app.exception
    assert len(app.error) == 1
    assert "Файл не найден" in app.error[0].value


def test_ui_starts_with_streamlit_cli():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    process = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.headless", "true",
            "--server.address", "127.0.0.1",
            "--server.port", str(port),
            "--browser.gatherUsageStats", "false",
        ],
        cwd=UI_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )
    health_url = f"http://127.0.0.1:{port}/_stcore/health"
    deadline = time.monotonic() + 15
    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise AssertionError(f"Streamlit завершился с кодом {process.returncode}")
            try:
                with urllib.request.urlopen(health_url, timeout=1) as response:
                    assert response.status == 200
                    assert response.read().decode("utf-8").strip() == "ok"
                    return
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.2)
        raise AssertionError("Streamlit UI не запустился за 15 секунд")
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def test_ui_displays_new_threat_types(tmp_path):
    records = (
        make_log_line("400", "198.51.100.30") * 50
        + make_log_line("429", "198.51.100.31") * 50
        + make_log_line("503", "198.51.100.32") * 50
    )
    log_path = tmp_path / "threats.log"
    log_path.write_text(records, encoding="utf-8")
    app = AppTest.from_file(str(UI_DIR / "app.py")).run(timeout=15)
    app.text_input[0].set_value(str(log_path))
    app.button[0].click().run(timeout=15)

    assert not app.exception
    assert not app.error, [message.value for message in app.error]
    assert len(app.dataframe) == 1
    displayed_types = set(app.dataframe[0].value["Тип атаки"])
    assert displayed_types == {
        "Подозрительная серия некорректных запросов (HTTP 400)",
        "Частое превышение лимита запросов (HTTP 429)",
        "Аномальный всплеск ошибок сервера (HTTP 5xx)",
    }

