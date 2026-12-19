#!/usr/bin/env bash
# Start PaisaBodyguard's local voice engine (Hugging Face speech-to-speech) on http://127.0.0.1:8765.
#
#   scripts/local_voice/run.sh
#
# Keep this Terminal window open while people talk to PaisaBodyguard. Press Ctrl+C to stop.
# Models are chosen by the Mac's memory (override with LOCAL_VOICE_LLM / LOCAL_VOICE_STT in .env):
#   16 GB or more: Whisper large-v3-turbo (better Hindi) + Qwen3-4B
#   less:          Whisper small + Qwen3-1.7B
# All free: Whisper (MIT), Qwen3 (Apache-2.0), Kokoro-82M voice (Apache-2.0), Silero VAD (MIT).
set -euo pipefail
cd "$(dirname "$0")/../.."

if [[ ! -x .voice-venv/bin/speech-to-speech ]]; then
  echo "The voice engine isn't installed yet. Run: scripts/local_voice/setup_mac.sh"
  exit 1
fi

# Read optional overrides from .env (lines like LOCAL_VOICE_LLM=...)
if [[ -f .env ]]; then
  while IFS='=' read -r k v; do
    v="${v%\"}"; v="${v#\"}"
    case "$k" in LOCAL_VOICE_LLM|LOCAL_VOICE_STT|LOCAL_VOICE_PORT|LOCAL_AI) export "$k=$v";; esac
  done < <(grep -E '^(LOCAL_VOICE_LLM|LOCAL_VOICE_STT|LOCAL_VOICE_PORT|LOCAL_AI)=' .env || true)
fi

mem_gb=$(( $(sysctl -n hw.memsize 2>/dev/null || echo 8589934592) / 1073741824 ))
if (( mem_gb >= 16 )); then
  llm_default="mlx-community/Qwen3-4B-4bit"; stt_default="mlx-community/whisper-large-v3-turbo"
else
  llm_default="mlx-community/Qwen3-1.7B-4bit"; stt_default="mlx-community/whisper-small-mlx"
fi
LLM="${LOCAL_VOICE_LLM:-$llm_default}"
STT="${LOCAL_VOICE_STT:-$stt_default}"
PORT="${LOCAL_VOICE_PORT:-8765}"

echo "PaisaBodyguard local voice engine"
echo "  Memory: ${mem_gb} GB · listening: ${STT} · thinking: ${LLM} · voice: Kokoro-82M"
echo "  First start downloads the models (a few GB) and can take several minutes."
echo "  Ready when you see 'Uvicorn running on http://127.0.0.1:${PORT}'. Keep this window open."
echo

# The free local AI for the Triage, Drafter and Checker agents (OpenAI-compatible, port 8766).
# It runs alongside the voice engine and stops with it. Set LOCAL_AI=off in .env to skip it.
if [[ "${LOCAL_AI:-on}" != "off" && -x .voice-venv/bin/mlx_lm.server ]]; then
  echo "  Local AI for the agents: ${LLM} on http://127.0.0.1:8766 (log: .voice-venv/local-ai.log)"
  .voice-venv/bin/mlx_lm.server --model "$LLM" --host 127.0.0.1 --port 8766 > .voice-venv/local-ai.log 2>&1 &
  AI_PID=$!
  trap 'kill $AI_PID 2>/dev/null' EXIT INT TERM
elif [[ "${LOCAL_AI:-on}" != "off" ]]; then
  echo "  (Local AI for the agents not installed. To add it, run once:  VIRTUAL_ENV=.voice-venv uv pip install mlx-lm)"
fi

.voice-venv/bin/speech-to-speech serve \
  --host 127.0.0.1 --port "$PORT" \
  --stt mlx-audio-whisper --mlx_audio_whisper_model_name "$STT" \
  --llm_backend mlx-lm --model_name "$LLM" \
  --tts kokoro \
  --language auto
