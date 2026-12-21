# 013. Free, local voice assistant: Hugging Face speech-to-speech

Date: 19 Dec 2026 · Status: accepted (adds `VOICE_PROVIDER=local`; AnveVoice and OpenAI stay available)

## Context
The team wants a free, open-source voice agent that runs on the laptop with no paid API. Compared on 19 Dec 2026:

| | huggingface/speech-to-speech | Pipecat (local services) | FastRTC + own pipeline |
|---|---|---|---|
| Licence | Apache-2.0 | BSD-2-Clause | MIT |
| Ready local voice agent on a Mac | yes (MLX) | parts only | no (demos use paid APIs) |
| Browser protocol | OpenAI Realtime (WebSocket, WebRTC) | own JS SDK | FastAPI mount |
| Reuse of the existing PaiseBodyguard dock | yes, same protocol | no | no |

Rejected: Kyutai Moshi (English only; FAQ: not on M1-class Macs), Kyutai Unmute (CUDA GPU only), the Hugging Face Spaces found (hosted paid APIs, or broken).

## Decision
- **Engine:** `speech-to-speech==1.1.0` (Apache-2.0), installed into `.voice-venv` (Python 3.12) by `scripts/local_voice/setup_mac.sh`, started by `scripts/local_voice/run.sh` on `127.0.0.1:8765`.
- **Models (all free, permissive):** Silero VAD (MIT); Whisper through MLX (MIT; `large-v3-turbo` on 16 GB+, `small` below); Qwen3 4-bit (Apache-2.0; 4B on 16 GB+, 1.7B below); Kokoro-82M (Apache-2.0; switches to a Hindi voice when it hears Hindi). Avoided: OmniVoice and Phonon (non-commercial weights) and Parakeet (no Hindi).
- **Browser:** the existing dock (`web/voice.js`) with `GHA_VOICE_PROVIDER = "local"`. It gets the persona, rules, tools and the engine's WebSocket address from `POST /api/voice/local/session`, then opens `ws://127.0.0.1:8765/v1/realtime` directly, which is the transport the engine's own demo uses by default. Microphone audio is resampled to 24 kHz PCM16 in an AudioWorklet and sent as `input_audio_buffer.append`; replies arrive as `response.output_audio.delta` and play through Web Audio. The microphone is muted while PaiseBodyguard speaks (half-duplex), so laptop speakers can't make it interrupt itself. `LOCAL_VOICE_URL` may only point at this computer.
- **Why not WebRTC for local:** first tried. On the team's Mac, WebRTC ("connecting took too long") failed to connect, because ICE/UDP depends on firewall, VPN and network settings. The WebRTC proxy (`/api/voice/local/calls`, heartbeat and hang-up) stays in place but the dock no longer uses it.
- **Guardrails unchanged:** guide-only tools, the `isTrusted` guard in `app.js`, and server-side gates.

## Consequences
- ₹0 to run; the voice never leaves the laptop. The first start downloads about 2–4 GB of models.
- Quality depends on the Mac: small models are weaker at Hindi and at tool use. Kokoro grades its own Hindi voices "C".
- One conversation at a time (the engine has one pipeline by default). A second visitor gets a friendly "someone else is talking" message.
- The booth website on a static host has no voice (no laptop engine).
- The local engine gets **short instructions** (`prompts/voice_local.md`, about 2,500 characters instead of 7,400). They keep every safety rule; small models answer faster and follow short prompts better.
- **Released engine:** `speech-to-speech==1.1.0` has no `/v1/realtime/capabilities`, so engine detection uses `/v1/pool`. Calls to the engine bypass macOS system proxy settings.
- **Stuck slots (WebRTC only):** the engine frees its single slot only when WebRTC reports closed or failed. So the dock sends a heartbeat every 15 s and a hang-up on End or page exit. When a new call finds the slot taken by a call silent for 45 s, `server.py` releases it (`release_stale_calls`). A live call is never taken over.

## What was verified (19 Dec 2026, on a 4-core Linux CPU machine; the Mac MLX path could not be run here)
- Verified with the real engine (Whisper-base, Qwen3-0.6B / SmolLM2-360M, Kokoro, all on CPU):
  - The browser connects over WebRTC through `server.py`.
  - Persona, rules and tools arrive (`session.update`).
  - A spoken question played into the microphone was transcribed exactly and shown in the dock.
  - The assistant's voice plays in the browser.
  - With the instructions, the engine answers "What is a UTR number?" correctly.
  - End frees the slot immediately.
  - The person stays on step 1 with Continue locked.
- **Update, WebSocket transport, released engine 1.1.0:** the full loop passed here. It connected in about 1 s; the spoken question was transcribed exactly; a full spoken answer played in the browser; asking to skip left the page on step 1. `tests/e2e/local_voice_e2e.js`.
- **Earlier (WebRTC, CPU):** full spoken answers over a live audio call were not verified on this CPU machine. With live audio streaming and any real prompt, the CPU "transformers" generation path stops after the first token; without audio, the same prompts give full answers. Macs use the separate MLX generation path, which upstream tests on Apple Silicon CI. The first real end-to-end test is on the Mac. If replies are cut short there, set `LOCAL_VOICE_LLM=mlx-community/Qwen3-1.7B-4bit` in `.env` and restart `run.sh`.
- Linux setup notes (not needed on a Mac): pin `torch==2.11.0` (Silero VAD needs `torch.jit`) and `transformers==5.18.0` (as the Mac pins), and pre-install `en_core_web_sm`.
