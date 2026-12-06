@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
    goto finished
)
if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" main.py
    goto finished
)
if exist "..\..\.venv\Scripts\python.exe" (
    "..\..\.venv\Scripts\python.exe" main.py
    goto finished
)
python main.py
:finished
if errorlevel 1 (
    echo.
    echo 실행에 실패했습니다. README.md의 실행 방법을 확인하세요.
    echo VS Code에서 pygame-ce를 설치한 Python을 선택해 main.py를 실행할 수도 있습니다.
    pause
)
endlocal
