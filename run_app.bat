@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Create it with:
    echo   python -m venv .venv
    echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)
echo Starting Odisha Rooftop Solar Adoption Platform...
echo Open http://localhost:8501 in your browser (press Ctrl+C to stop).
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8501
