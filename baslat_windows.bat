@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem Python 3.11 veya ustu gerekir.
if not exist ortam\Scripts\python.exe (
  py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>nul && py -3 -m venv ortam
)
if not exist ortam\Scripts\python.exe (
  python -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>nul && python -m venv ortam
)
if not exist ortam\Scripts\python.exe (
  echo Python 3.11 veya ustu bulunamadi. python.org/downloads adresinden kurun.
  echo Kurulumda "Add python.exe to PATH" kutusunu isaretleyin.
  pause
  exit /b 1
)

echo Gerekli paketler kuruluyor (ilk acilista birkac dakika surebilir)...
ortam\Scripts\python -m pip install -q --upgrade pip
ortam\Scripts\python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Paketler kurulamadi. Internet baglantinizi kontrol edin.
  pause
  exit /b 1
)
ortam\Scripts\python -m streamlit run app.py
pause
