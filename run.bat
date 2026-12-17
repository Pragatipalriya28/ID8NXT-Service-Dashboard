@echo off
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    set "SSLKEYLOGFILE="
    python -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)
python app.py
