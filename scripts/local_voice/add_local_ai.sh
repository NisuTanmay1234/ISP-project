#!/usr/bin/env bash
# Add the free local AI for the Triage, Drafter and Checker agents (mlx-lm, MIT) to an existing
# .voice-venv. Only needed if you ran setup_mac.sh before 19 Dec 2026. Then restart run.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ -d .voice-venv ]] || { echo "Run scripts/local_voice/setup_mac.sh first."; exit 1; }
command -v uv >/dev/null 2>&1 || export PATH="$HOME/.local/bin:$PATH"
uv pip install --python .voice-venv/bin/python mlx-lm
echo "Done. Restart the engine: scripts/local_voice/run.sh"
