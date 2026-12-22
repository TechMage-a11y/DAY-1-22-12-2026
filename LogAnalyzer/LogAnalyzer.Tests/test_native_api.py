import ctypes
import json
from pathlib import Path

from test_support import find_cpp_dll


def test_cpp_dll_returns_error_json_and_frees_result():
    library = ctypes.CDLL(str(Path(find_cpp_dll()).resolve()))
    library.analyze_log_file.argtypes = [ctypes.c_char_p]
    library.analyze_log_file.restype = ctypes.c_void_p
    library.free_analysis_result.argtypes = [ctypes.c_void_p]
    library.free_analysis_result.restype = None

    result_pointer = library.analyze_log_file(None)
    assert result_pointer
    try:
        result = json.loads(ctypes.string_at(result_pointer).decode("utf-8"))
    finally:
        library.free_analysis_result(result_pointer)

    assert result == {"error": "Не указан путь к файлу логов"}
