@echo off
title Steel Plant Energy Dashboard
cd /d "%~dp0\.."
set PY=python
where py >nul 2>nul && set PY=py
echo Menyiapkan dashboard, mohon tunggu (pertama kali bisa 1-3 menit)...
%PY% -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo.
  echo Gagal menginstall library. Pastikan Python sudah terpasang dan laptop terhubung ke internet.
  pause
  exit /b
)
echo.
echo Dashboard berjalan di http://localhost:8501
echo JANGAN tutup jendela ini selama dashboard dipakai. Tutup jendela ini untuk mematikan dashboard.
start "" cmd /c "timeout /t 6 >nul & start http://localhost:8501"
%PY% -m streamlit run dashboard\app.py --server.headless true --browser.gatherUsageStats false
pause
