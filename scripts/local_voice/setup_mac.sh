#!/usr/bin/env bash
# One-time setup of PaisaBodyguard's free, local voice engine on an Apple Silicon Mac.
#
#   scripts/local_voice/setup_mac.sh
#
# Installs Hugging Face speech-to-speech 1.1.0 (Apache-2.0) into its own folder, .voice-venv, with
# Python 3.12. The app itself keeps running on your usual Python; nothing else on the Mac is changed.
# No paid API, no account and no API key. The models (about 2–4 GB) download on the first start.
set -euo pipefail
cd "$(dirname "$0")/../.."

if [[ "$(uname -s)" != "Darwin" || "$(uname -m)" != "arm64" ]]; then
  echo "This setup is for Apple Silicon Macs (M1 or newer). On other machines see docs/adr/013."
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  if [[ -x "$HOME/.local/bin/uv" ]]; then
    export PATH="$HOME/.local/bin:$PATH"
  else
    echo "Installing uv (free, open-source Python installer by Astral, MIT/Apache-2.0)…"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
  fi
fi

echo "Creating .voice-venv with Python 3.12…"
uv venv --allow-existing --python 3.12 .voice-venv  # a rerun keeps what is already installed
export VIRTUAL_ENV="$PWD/.voice-venv"

echo "Installing the voice engine (this can take a few minutes)…"
uv pip install "speech-to-speech[webrtc,kokoro]==1.1.0" \
  "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"

echo "Installing the local AI server for the Triage, Drafter and Checker agents (mlx-lm, MIT)…"
uv pip install mlx-lm

echo
echo "Done. Next:"
echo "  1. Add VOICE_PROVIDER=local to .env (scripts/local_voice/use_local.sh does it for you)."
echo "  2. Start the engine:  scripts/local_voice/run.sh"
echo "  3. In another Terminal window, start the app:  python3 server.py"
