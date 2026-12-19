#!/usr/bin/env bash
# Switch the app and booth website to the local voice engine (sets VOICE_PROVIDER=local in .env).
set -euo pipefail
cd "$(dirname "$0")/../.."
touch .env
grep -v '^VOICE_PROVIDER=' .env > .env.tmp || true
mv .env.tmp .env
printf 'VOICE_PROVIDER=local\n' >> .env
echo "VOICE_PROVIDER=local saved in .env. Restart the app server (python3 server.py)."
