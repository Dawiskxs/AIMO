# AIMO — AI Session Orchestrator ("Aimee")

AIMO is a Flask web application that drives interactive hardware (an **OSSM** linear actuator, a **DG-Lab Coyote 3.0** e-stim unit, or any toy exposed through **Buttplug/Intiface**) from an AI persona. A large language model (Google Gemini/Gemma, Groq-hosted, OpenRouter-hosted, or a local Ollama / OpenAI-compatible server) generates a running stream of *turns* — each turn is a line of speech plus a narrative **intent** and an **intensity**. The orchestrator translates those intents into concrete device motion, optionally speaks the text with local **Kokoro / Piper / Breeze TTS** (re-timbred by an **RVC** voice-conversion pass and lip-synced onto a **VRM avatar**), and can cut to interactive video clips streamed from a **Stash** media server (whose funscripts drive the device).

The browser UI is a tabbed control panel; all state lives in memory for the lifetime of the Flask process.

---

## Table of contents

- [Features](#features)
- [Download & run](#download--run)
- [Quick start (from source)](#quick-start-from-source)
- [Building a release](#building-a-release)
- [Architecture](#architecture)
- [Settings](#settings)
- [Prompt storage](#prompt-storage)
- [Language support](#language-support)
- [Authoring intents and patterns](#authoring-intents-and-patterns)
- [HTTP API](#http-api)
- [Project structure](#project-structure)
- [Configuration reference](#configuration-reference)
- [Dependencies](#dependencies)

---

## Features

- **AI-generated sessions** — a persona produces speech + intent + intensity per turn, paced and de-duplicated to avoid repetition.
- **Four AI back ends** — Google Generative AI (Gemini/Gemma), Groq, OpenRouter (free-tier models), and any local OpenAI-compatible server (Ollama, LM Studio, llama.cpp, vLLM) — switchable per session.
- **Intent -> motion compiler** — narrative intents (`tease`, `build`, `reward`, `settle`, `stop`) plus a 0.0-1.0 intensity are compiled to concrete device commands via per-intent JSON "bands" with weighted random variations.
- **Multiple devices** — OSSM on custom firmware (WebSocket or serial) or stock KinkyMakers firmware (BLE), Coyote 3.0 (BLE), and Buttplug/Intiface toys, behind a common device abstraction with a live state stream.
- **Stash media server** — pull random tagged scenes, proxy their video through Flask (keeping the API key server-side), and drive the device from each scene's funscript. Optional SOCKS5 tunnelling.
- **Funscript playback** — upload/load `.funscript` files or play scene funscripts, with seek/pause/resume and latency/invert tuning.
- **Local TTS** — **Kokoro, Piper, and Breeze** synthesize speech with word-level timing so the UI highlights each word as it is spoken, plus a phoneme-aligned viseme track.
- **Custom voice (RVC)** — an optional frame-synchronous voice-conversion pass re-timbres TTS output into a trained target voice without changing its duration, so word timings and lip-sync stay valid.
- **Speaking avatar** — a VRM model on the AI tab breathes, blinks and lip-syncs to each spoken line, driven by the viseme track off the audio element's own clock.
- **Live feedback** — like / love / dislike / ban any displayed line; reactions are fed back into the prompt to steer the AI, and bans persist across sessions so a banned line is never spoken again.
- **Fully settable runtime config** — generation params, pacing/buffering, timeouts, TTS voice, device limits, and more, all editable from the Settings tab with a global save and per-service connectivity tests.
- **Built-in emulators** — a standalone OSSM firmware emulator and a one-click serial (PTY) emulator for development without hardware.

---

## Download & run

The easiest way to run AIMO is the **single-file binary** — no Python, no `pip`, no setup. Grab the one for your platform from the [Releases page](https://github.com/Dawiskxs/AIMO/releases):

| Platform | File |
|----------|------|
| Windows  | `AIMO-Setup-x64-v2.exe` (installer) or portable `AIMO.exe` |

Then run it:

On Windows, just double-click `AIMO-Setup-x64-v2.exe` to install, or run the portable `AIMO.exe` from the `dist/AIMO/` folder.

The app starts a local server and **opens your browser automatically** at <http://localhost:5000>. To set up an AI back end, open the **Settings** tab, paste a Google, Groq and/or OpenRouter API key, **Save All**, then press **Test Connection**. Once a key validates, its models unlock on the **AI Session** tab. For a fully local setup, fill in the **Local (Ollama)** card's base URL instead — no key required.

> **Text-to-speech IS included in the binary.** All three TTS backends (Kokoro, Piper, Breeze) are bundled in the prebuilt binaries via PyInstaller. No extra installation needed.

---

## Quick start (from source)

```bash
pip install -r requirements.txt
python main.py
```

Open <http://localhost:5000> (set `AIMEE_OPEN_BROWSER=1` to auto-open it as the binary does).

`requirements.txt` covers the core (Flask, `google-genai`, `websockets`, `pyserial`) plus Coyote BLE support and all TTS dependencies (Kokoro, Piper, Breeze, PyTorch).

**All TTS backends work from source** — just install requirements.txt and you have Kokoro, Piper, and Breeze available.

---

## Building a release

Releases are built with [PyInstaller](https://pyinstaller.org/) from [`aimo.spec`](aimo.spec), which bundles the interpreter, all dependencies (including the full TTS stack: Kokoro, Piper, Breeze, PyTorch), and the read-only data (prompts, intents, built-in patterns, templates, static assets) into one executable.

```bash
pip install -r requirements.txt pyinstaller
pyinstaller aimo.spec
# -> dist/AIMO/ (or dist/AIMO.exe on Windows)
```

> **Windows build helper.** Use `run_aimo.bat` for an interactive menu to build/debug/run the executable and installer.

---

## Prompt storage

Prompts live under `prompts/` in a three-layer hierarchy:

```
prompts/
├── base/              # immutable source files (shipped with app)
├── current/           # editable overrides (user uploads)
└── {lang}/            # language-specific prompts (en, cs, de, etc.)
    ├── full_prompt.txt
    ├── system_prompt.txt
    ├── devices/
    │   ├── generic.txt
    │   ├── ossm.txt
    │   ├── coyote.txt
    │   ├── buttplug.txt
    │   └── none.txt
    ├── examples/
    │   └── big/
    ├── seeds/
    │   ├── persona_moods.txt
    │   └── pacing_strategies.txt
    ├── tasks/
    │   └── user_turn_task.txt
    ├── wordlist.txt
    └── traits.txt
```

Resolution order (first match wins):
1. `prompts/current/{lang}/...` — user overrides
2. `prompts/{lang}/...` — language-specific base files
3. `prompts/base/...` — fallback base files (English)

---

## Project structure

```text
AIMO/
├── main.py                 # Entry point
├── app_factory.py          # Flask app factory (logging, routes, default device)
├── routes.py               # All HTTP routes; owns the orchestrator + funscript player
├── config.py               # Central defaults (env-overridable); pattern->slot map
├── settings_store.py       # Local settings load / normalize / save
├── orchestrator.py         # Producer/consumer loops + session lifecycle
├── ai_connector.py         # Google, Groq, OpenRouter & local/Ollama stateful chat connectors
├── brain.py                # Session/creative coordinator
├── prompt_builder.py       # System / seed / per-turn prompt construction
├── prompt_store.py         # base/current prompt resolution
├── response_parser.py      # Raw model text -> Turn objects
├── intent_compiler.py      # (intent, intensity) -> CompiledCommand
├── pattern_loader.py       # Loads patterns/*.json
├── session_manager.py      # In-memory turns + effective device state
├── feedback_store.py       # Persistent banned-phrase store (cross-session feedback)
├── stash_client.py         # Stash GraphQL/media client (+ stdlib SOCKS5)
├── funscript_player.py     # Funscript scheduling/playback
├── tts.py                  # Kokoro/Piper/Breeze TTS with word timing + visemes + cache
├── rvc_client.py           # Client for the RVC worker (must NOT be named rvc.py)
├── rvc_worker.py           # Persistent RVC voice-conversion worker (Applio venv)
├── devices/
│   ├── base.py             # AbstractDevice + DeviceState
│   ├── ossm.py             # OSSM, custom firmware (WebSocket / serial)
│   ├── ossm_ble.py         # OSSM, stock KinkyMakers firmware (BLE)
│   ├── coyote_ble.py       # Coyote 3.0 (BLE)
│   ├── buttplug.py         # Buttplug v3 client -> Intiface Central
│   ├── stroke_patterns.py  # Percent-space port of the OSSM firmware patterns
│   └── registry.py         # Active-device factory/singleton
├── intents/                # <intent>/<intensity-band>.json
├── patterns/               # Motion patterns + custom/ and funscripts/ + videos/
├── prompts/{base,current,catalog,en,cs,de}/
├── templates/              # index.html + tab_*.html partials
├── static/
│   ├── css/, js/           # UI styles and per-tab scripts (incl. avatar.js)
│   ├── vendor/             # Vendored three.js + three-vrm
│   └── models/             # avatar.glb goes here (not committed)
├── RVC/                    # Applio checkout, trained voice model, blended voices
└── logs/                   # API response logs
```