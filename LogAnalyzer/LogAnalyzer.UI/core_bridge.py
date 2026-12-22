import ctypes
import json
import subprocess
from functools import cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = BASE_DIR / "build.bat"
DLL_PATH = BASE_DIR / "x64" / "Release" / "LogAnalyzer.Core.dll"

def build_cpp_core() -> None:
    if not BUILD_SCRIPT.exists():
        raise FileNotFoundError(
            f"Не найдена ни библиотека DLL, ни скрипт сборки {BUILD_SCRIPT}. "
            "Соберите проект LogAnalyzer.slnx вручную в Visual Studio."
        )

    result = subprocess.run(
        ["cmd.exe", "/c", str(BUILD_SCRIPT)],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Ошибка автоматической сборки C++ ядра через build.bat:\n"
            f"{result.stdout}\n{result.stderr}"
        )

def find_cpp_dll() -> str:
    possible_paths = (
        DLL_PATH,
        BASE_DIR / "LogAnalyzer.Core" / "x64" / "Release" / "LogAnalyzer.Core.dll",
        BASE_DIR / "x64" / "Debug" / "LogAnalyzer.Core.dll",
    )
    if dll_file := next((path for path in possible_paths if path.is_file()), None):
        return str(dll_file)

    build_cpp_core()
    return str(DLL_PATH)

@cache
def _load_cpp_library(dll_path: str) -> ctypes.CDLL:
    cpp_lib = ctypes.CDLL(dll_path)
    cpp_lib.analyze_log_file.argtypes = [ctypes.c_char_p]
    cpp_lib.analyze_log_file.restype = ctypes.c_void_p
    cpp_lib.free_analysis_result.argtypes = [ctypes.c_void_p]
    cpp_lib.free_analysis_result.restype = None
    return cpp_lib


def run_cpp_analysis(log_file_path: str | Path, dll_path: str | Path | None = None) -> dict:
    dll_file = Path(dll_path or find_cpp_dll()).resolve()
    log_file = Path(log_file_path)
    if not dll_file.is_file():
        raise FileNotFoundError("Не удалось найти или собрать библиотеку LogAnalyzer.Core.dll.")
    if not log_file.is_file():
        raise FileNotFoundError(f"Файл логов не найден: {log_file}")

    cpp_lib = _load_cpp_library(str(dll_file))
    result_pointer = cpp_lib.analyze_log_file(str(log_file).encode("utf-8"))
    if not result_pointer:
        raise MemoryError("C++ модуль не смог выделить память для результата анализа.")

    try:
        json_str = ctypes.string_at(result_pointer).decode("utf-8", errors="replace")
    finally:
        cpp_lib.free_analysis_result(result_pointer)

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Некорректный JSON от C++ библиотеки: {e}\nВывод: {json_str}")

    if "error" in data:
        raise RuntimeError(f"Ошибка C++ модуля: {data['error']}")

    return data
