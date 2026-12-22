@echo off
chcp 65001 > nul
echo Сборка C++ ядра LogAnalyzer.Core (Release x64)

set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"

if not exist "%VSWHERE%" (
    echo [ОШИБКА] Утилита vswhere.exe не найдена. Убедитесь, что установлена Visual Studio.
    exit /b 1
)

for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -requires Microsoft.Component.MSBuild -find MSBuild\**\Bin\MSBuild.exe`) do (
    set "MSBUILD=%%i"
)

if not defined MSBUILD (
    echo [ОШИБКА] MSBuild.exe не найден. Проверьте компоненты Visual Studio.
    exit /b 1
)

echo Найден сборщик: "%MSBUILD%"
"%MSBUILD%" "%~dp0LogAnalyzer.slnx" /p:Configuration=Release /p:Platform=x64 /m

if %errorlevel% neq 0 (
    echo [ОШИБКА] Сборка завершилась с ошибкой!
    exit /b %errorlevel%
)

echo [OK] Сборка успешно завершена!
exit /b 0
