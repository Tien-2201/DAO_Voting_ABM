@echo off
cd /d "%~dp0"
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
REM First launch downloads Uniswap Governance data from Snapshot into data\real\uniswap_governance\
streamlit run app.py
