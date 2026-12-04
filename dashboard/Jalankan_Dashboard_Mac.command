#!/bin/bash
cd "$(dirname "$0")/.."
echo "Menyiapkan dashboard, mohon tunggu (pertama kali bisa 1-3 menit)..."
python3 -m pip install -q -r requirements.txt || { echo "Gagal menginstall library. Pastikan Python sudah terpasang dan ada internet."; read -r; exit 1; }
echo "Dashboard berjalan di http://localhost:8501 - JANGAN tutup jendela ini selama dashboard dipakai."
(sleep 6; open http://localhost:8501) &
python3 -m streamlit run dashboard/app.py --server.headless true --browser.gatherUsageStats false
