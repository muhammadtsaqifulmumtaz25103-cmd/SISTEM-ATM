@echo off
cd /d "%~dp0"
py -m streamlit run ui/app.py
pause
