import subprocess
import sys

from log_generator import generate_logs
from py_benchmark import run_python_benchmark
from test_support import SAMPLE_LOG, TESTS_DIR, run_cpp_analysis


def run_unit_tests() -> None:
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", str(TESTS_DIR)], cwd=TESTS_DIR)
    if result.returncode:
        raise RuntimeError(f"pytest завершился с кодом {result.returncode}")


def ensure_sample_log(lines: int = 500_000) -> None:
    if not SAMPLE_LOG.is_file():
        print(f"Файл {SAMPLE_LOG.name} не найден. Запускаю генератор...")
        generate_logs(SAMPLE_LOG, total_lines=lines)


def run_comparison_benchmark() -> None:
    cpp_result = run_cpp_analysis(SAMPLE_LOG)
    python_result = run_python_benchmark(str(SAMPLE_LOG))
    cpp_ms = cpp_result["elapsed_ms"]
    python_ms = python_result["elapsed_ms"]
    faster = "C++" if cpp_ms <= python_ms else "Python"
    ratio = max(cpp_ms, python_ms) / min(cpp_ms, python_ms) if min(cpp_ms, python_ms) > 0 else 0

    print("\nСравнительный бенчмарк (500 000 строк)")
    print(f"  * C++ ядро (DLL):        {cpp_ms:.2f} мс")
    print(f"  * Чистый Python:         {python_ms:.2f} мс")
    print(f"  * Быстрее:               {faster} в {ratio:.1f} раза")


def run_benchmark_menu() -> None:
    print("\nВыбор языка для бенчмарка")
    print("1. Только C++ ядро (DLL)")
    print("2. Только чистый Python")
    print("3. Сравнить оба (C++ vs Python)")
    lang_choice = input("Ваш выбор (1-3): ").strip()
    ensure_sample_log()

    if lang_choice == "1":
        result = run_cpp_analysis(SAMPLE_LOG)
        print(f"\n[C++ Ядро] Обработано {result['total_lines']} строк за {result['elapsed_ms']:.2f} мс.")
    elif lang_choice == "2":
        result = run_python_benchmark(str(SAMPLE_LOG))
        print(f"\n[Чистый Python] Обработано {result['total_lines']} строк за {result['elapsed_ms']:.2f} мс.")
    elif lang_choice == "3":
        run_comparison_benchmark()
    else:
        print("Неверный выбор.")


def main_menu() -> None:
    while True:
        print("Панель тестирования LogAnalyzer.Tests")
        print("1. Запустить тесты через pytest (ядро, генератор и UI)")
        print("2. Запустить бенчмарк скорости (выбор языка)")
        print("3. Сгенерировать новый файл access.log (500 000 строк)")
        print("4. Запустить всё сразу (генерация + тесты + бенчмарк)")
        print("0. Выход")
        choice = input("\nВыберите действие (0-4): ").strip()

        try:
            if choice == "1":
                run_unit_tests()
            elif choice == "2":
                run_benchmark_menu()
            elif choice == "3":
                generate_logs(SAMPLE_LOG, total_lines=500_000)
            elif choice == "4":
                generate_logs(SAMPLE_LOG, total_lines=500_000)
                run_unit_tests()
                run_comparison_benchmark()
            elif choice == "0":
                print("Выход из панели тестирования.")
                break
            else:
                print("Пожалуйста, введите число от 0 до 4.")
        except Exception as error:
            print(f"\n[ОШИБКА] {error}")


if __name__ == "__main__":
    main_menu()
