@echo off
cd /d "%~dp0"
docker compose up -d db
docker compose --profile test run --rm --build test
pause
