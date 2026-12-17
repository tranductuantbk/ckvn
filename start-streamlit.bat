@echo off
REM Chay ban Streamlit tren may (mo trinh duyet tai http://localhost:8501)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Chua co .venv - hay chay start.bat mot lan truoc.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
".venv\Scripts\python.exe" -m streamlit run streamlit_app.py
pause
