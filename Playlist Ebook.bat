@echo off
cd /d "%~dp0"
title Playlist Ebook (close this window to stop the app)
start "" /b cmd /c "timeout /t 6 >nul & start http://127.0.0.1:8601"
uv run streamlit run app.py --server.address 127.0.0.1 --server.headless true --server.port 8601
pause
