@echo off
cd /d "%~dp0"
docker compose exec backend python -m app.disa_aktar
pause
