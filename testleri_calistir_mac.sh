#!/bin/bash
# Test belgesindeki senaryoları ayrı bir test veritabanında çalıştırır.
cd "$(dirname "$0")" || exit 1
docker compose up -d db || exit 1
docker compose --profile test run --rm --build test
