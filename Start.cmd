@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || goto failed
)
if not exist ".venv\ready-streamlit-169" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
  echo ready>.venv\ready-streamlit-169
)
if /i "%~1"=="phone" (
  .venv\Scripts\python.exe phone.py
  if errorlevel 1 goto failed
  exit /b
)
.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
exit /b
:failed
echo Check Python 3.13 and your internet connection.
pause
