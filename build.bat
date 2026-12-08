@echo off
REM Builds "dist\SN Filter.exe". Run from this folder in a normal Command Prompt.
if not exist .venv (
    py -3 -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip >nul
pip install -r requirements-build.txt || goto :error
pyinstaller --clean --noconfirm sn_filter.spec || goto :error
echo.
echo Built: dist\SN Filter.exe
goto :eof
:error
echo Build failed.
exit /b 1
