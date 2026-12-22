@echo off
chcp 65001 >nul
cd /d "%~dp0"
if "%SITE_PORTU%"=="" set SITE_PORTU=8642
set ADRES=http://localhost:%SITE_PORTU%

where docker >nul 2>nul || (echo Docker bulunamadi. Docker Desktop kurun: https://www.docker.com/products/docker-desktop & pause & exit /b 1)
docker info >nul 2>nul || (echo Docker calismiyor. Docker Desktop uygulamasini acin, hazir olunca tekrar deneyin. & pause & exit /b 1)

echo Sistem baslatiliyor. Ilk acilista 3-5 dakika surebilir...
docker compose up --build -d || (pause & exit /b 1)

echo Site hazirlaniyor...
for /l %%i in (1,1,90) do (
  curl -fs %ADRES%/api/ozet >nul 2>nul && goto hazir
  timeout /t 2 /nobreak >nul
)
echo Site 3 dakikada acilmadi. Ayrinti icin: docker compose logs backend
pause
exit /b 1

:hazir
echo Hazir: %ADRES%
start "" %ADRES%
echo Kapatmak icin: Docker Desktop'ta urun-muadil satirindaki durdur dugmesine basin ya da docker compose down yazin.
pause
