# AIMO â€” AI Session Orchestrator ("Aimee")

AIMO is a Flask web application that drives interactive hardware (an **OSSM** linear
actuator, a **DG-Lab Coyote 3.0** e-stim unit, or any toy exposed through
**Buttplug/Intiface**) from an AI persona. A large language model (Google Gemini/Gemma,
Groq-hosted, OpenRouter-hosted, or a local Ollama / OpenAI-compatible
server) generates a running stream of *turns* â€” each turn is a line of
speech plus a narrative **intent** and an **intensity**. The orchestrator translates
those intents into concrete device motion, optionally speaks the text with local
**Kokoro / Piper / Breeze TTS** (re-timbred by an **RVC** voice-conversion pass and lip-synced onto a
**VRM avatar**), and can cut to interactive video clips streamed from a **Stash** media
server (whose funscripts drive the device).

The browser UI is a tabbed control panel; all state lives in memory for the lifetime
of the Flask process.

---

## Table of contents

- [Features](#features)
- [Download & run](#download--run)
- [Quick start (from source)](#quick-start-from-source)
- [Building a release](#building-a-release)
- [Architecture](#architecture)
  - [The two-loop orchestrator](#the-two-loop-orchestrator)
  - [Lifecycle of a turn](#lifecycle-of-a-turn)
  - [The AI consumer / connectors](#the-ai-consumer--connectors)
  - [Local models (Ollama)](#local-models-ollama)
  - [Prompt system](#prompt-system)
  - [User feedback](#user-feedback)
  - [Intents and pattern translation](#intents-and-pattern-translation)
  - [Devices](#devices)
  - [Stash integration](#stash-integration)
  - [Funscript player](#funscript-player)
  - [Text-to-speech](#text-to-speech)
  - [RVC voice conversion](#rvc-voice-conversion)
  - [Speaking avatar](#speaking-avatar)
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

- **AI-generated sessions** â€” a persona produces speech + intent + intensity per turn, paced and de-duplicated to avoid repetition.
- **Four AI back ends** â€” Google Generative AI (Gemini/Gemma), Groq, OpenRouter (free-tier models), and any local OpenAI-compatible server (Ollama, LM Studio, llama.cpp, vLLM) â€” switchable per session.
- **Intent â†’ motion compiler** â€” narrative intents (`tease`, `build`, `reward`, `settle`, `stop`) plus a 0.0â€“1.0 intensity are compiled to concrete device commands via per-intent JSON "bands" with weighted random variations.
- **Multiple devices** â€” OSSM on custom firmware (WebSocket or serial) or stock KinkyMakers firmware (BLE), Coyote 3.0 (BLE), and Buttplug/Intiface toys, behind a common device abstraction with a live state stream.
- **Stash media server** â€” pull random tagged scenes, proxy their video through Flask (keeping the API key server-side), and drive the device from each scene's funscript. Optional SOCKS5 tunnelling.
- **Funscript playback** â€” upload/load `.funscript` files or play scene funscripts, with seek/pause/resume and latency/invert tuning.
- **Local TTS — **Kokoro, Piper, and Breeze** synthesize speech with word-level timing so the UI highlights each word as it is spoken, plus a phoneme-aligned viseme track.
- **Custom voice (RVC)** â€” an optional frame-synchronous voice-conversion pass re-timbres Kokoro's output into a trained target voice without changing its duration, so word timings and lip-sync stay valid.
- **Speaking avatar** â€” a VRM model on the AI tab breathes, blinks and lip-syncs to each spoken line, driven by the viseme track off the audio element's own clock.
- **Live feedback** â€” like / love / dislike / ban any displayed line; reactions are fed back into the prompt to steer the AI, and bans persist across sessions so a banned line is never spoken again.
- **Fully settable runtime config** â€” generation params, pacing/buffering, timeouts, TTS voice, device limits, and more, all editable from the Settings tab with a global save and per-service connectivity tests.
- **Built-in emulators** â€” a standalone OSSM firmware emulator and a one-click serial (PTY) emulator for development without hardware.

---

## Download & run

The easiest way to run AIMO is the **single-file binary** â€” no Python, no `pip`,
no setup. Grab the one for your platform from the
[Releases page](https://github.com/Dawiskxs/AIMO/releases):

| Platform | File |
|----------|------|
| Windows  | `AIMO-Setup-x64-v2.exe` (installer) or portable `AIMO.exe` |

Then run it:

On Windows, just double-click `AIMO-Setup-x64-v2.exe` to install, or run the portable `AIMO.exe` from the `dist/AIMO/` folder.

The app starts a local server and **opens your browser automatically** at
<http://localhost:5000>. To set up an AI back end, open the **Settings** tab, paste a
Google, Groq and/or OpenRouter API key, **Save All**, then press **Test Connection**.
Once a key validates, its models unlock on the **AI Session** tab. For a fully local
setup, fill in the **Local (Ollama)** card's base URL instead â€” no key required.

> **Where your data lives.** The binary is self-contained and read-only; everything
> you create or change at runtime â€” settings, custom patterns, uploaded
> funscripts/videos, prompt overrides, and logs â€” is written to `~/.config/aimee`
> (`%USERPROFILE%\.config\aimee` on Windows). Point it elsewhere with the
> `AIMEE_DATA_DIR` environment variable.

> **First launch warnings.** The binaries are unsigned. On macOS, clear the
> quarantine flag with `xattr -d com.apple.quarantine AIMO-macos-arm64` (or right-click
> â†’ Open). On Windows, choose **More info â†’ Run anyway** on the SmartScreen prompt.

> **Text-to-speech IS included in the binary.** All three TTS backends (Kokoro, Piper, Breeze) are bundled in the prebuilt binaries via PyInstaller. No extra installation needed.

---

## Quick start (from source)

```bash
pip install -r requirements.txt
python main.py
```

Open <http://localhost:5000> (set `AIMEE_OPEN_BROWSER=1` to auto-open it as the binary does).

`requirements.txt` covers the core (Flask, `google-genai`, `websockets`, `pyserial`) plus
Coyote BLE support. Running from source, all runtime data stays in the repo working tree
exactly as before.

**All TTS backends work from source** — just install requirements.txt and you have Kokoro, Piper, and Breeze available.



Two further pieces are optional and degrade gracefully when absent:
[**RVC voice conversion**](#rvc-voice-conversion) needs an Applio checkout with its own
virtualenv under `RVC/` (without it, you get plain Kokoro audio), and the
[**speaking avatar**](#speaking-avatar) needs a VRM model at `static/models/avatar.glb`
(without it, the avatar panel stays empty).

To set up an AI back end, open the **Settings** tab, paste a Google, Groq and/or
OpenRouter API key, **Save All**, then press **Test Connection**. Once a key validates,
its models unlock for selection on the **AI Session** tab. To run the model locally
instead, see [Local models (Ollama)](#local-models-ollama) â€” no key needed.

---

## Building a release

Releases are built with [PyInstaller](https://pyinstaller.org/) from
[`aimo.spec`](aimo.spec), which bundles the interpreter, all dependencies, and the
read-only data (prompts, intents, built-in patterns, templates, static assets) into one
executable.

```bash
pip install -r requirements.txt pyinstaller
pyinstaller aimo.spec
# â†’ dist/AIMO   (or dist/AIMO.exe on Windows)
```

Run the binary on the OS you want to ship for — PyInstaller does not cross-compile, so each platform's binary must be built on that platform. The [.github/workflows/release.yml](.github/workflows/release.yml) workflow does this automatically: push a version tag and it builds Windows binaries and
attaches them to a GitHub Release.

```bash
git tag v1.0.0
git push origin v1.0.0
```

> **What's bundled.** The TTS stack (Kokoro/PyTorch) is deliberately excluded
> ([`requirements-tts.txt`](requirements-tts.txt)), keeping the binary small. The build
> only installs [`requirements.txt`](requirements.txt), so even if Kokoro is present in
> your environment it is not pulled into the executable.

---

## Architecture

```
                                  â”Śâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
   Browser (tabbed UI)            â”‚            SessionOrchestrator             â”‚
   â”Śâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”   HTTP/SSE    â”‚                                            â”‚
   â”‚ setup/manual â”‚ â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–¶â”‚   generator loop â”€â”€â”      â”Śâ”€â”€ display loop â”‚
   â”‚ ai/funscript â”‚               â”‚   (producer)       â”‚      â”‚  (consumer)    â”‚
   â”‚ settings     â”‚ â—€â”€â”€â”€â”€ poll â”€â”€â”€â”‚        â”‚            â–Ľ      â–Ľ                â”‚
   â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”               â”‚        â”‚      â”Śâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”            â”‚
                                  â”‚        â”‚      â”‚ pending bufferâ”‚            â”‚
        routes.py  â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–¶â”‚        â–Ľ      â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”            â”‚
                                  â”‚   AI connector       â”‚                     â”‚
                                  â”‚ (Google/Groq/OpenR.) â”‚ every DISPLAY_      â”‚
                                  â”‚        â”‚             â”‚ INTERVAL seconds    â”‚
                                  â”‚        â–Ľ             â–Ľ                     â”‚
                                  â”‚   ResponseParser â†’ IntentCompiler          â”‚
                                  â”‚        â”‚             â”‚                     â”‚
                                  â”‚        â–Ľ             â–Ľ                     â”‚
                                  â”‚   Brain/Session   DeviceState â†’ device     â”‚
                                  â”‚   PromptBuilder      â”‚      TTS synth       â”‚
                                  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”Ľâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
                                                         â–Ľ
                              OSSM (WS/serial) Â· Coyote (BLE) Â· Stash video/funscript
```

Key modules:

| Module | Role |
|--------|------|
| `main.py` / `app_factory.py` | Entry point and Flask app factory (logging, route registration, default device). |
| `routes.py` | Every HTTP endpoint; owns the single `SessionOrchestrator` instance and the `FunscriptPlayer`. |
| `orchestrator.py` | The heart: producer/consumer loops, session lifecycle, settings application. |
| `ai_connector.py` | Stateful wrappers around the Google, Groq, OpenRouter and local (Ollama) chat APIs. |
| `brain.py` / `prompt_builder.py` | Compose the system prompt, seed prompt, and per-turn prompts. |
| `response_parser.py` | Extract structured turns (speech/intent/intensity) from raw model text. |
| `intent_compiler.py` | Map `(intent, intensity)` â†’ concrete device command. |
| `session_manager.py` | In-memory turn history + effective device state. |
| `feedback_store.py` | Persistent banned-phrase store for cross-session feedback (đźš«). |
| `devices/` | Device abstraction (`base`), implementations (`ossm`, `coyote_ble`, `buttplug`), the host-side `stroke_patterns` engine, and a `registry` singleton. |
| `stash_client.py` | GraphQL + media accessor for a Stash server, with stdlib SOCKS5 support. |
| `funscript_player.py` | Schedules funscript actions and streams positions to the device. |
| `tts.py` | Kokoro / Piper / Breeze TTS with word-level timing, a viseme track, and an on-disk cache. |
| `rvc_client.py` / `rvc_worker.py` | Persistent RVC voice-conversion worker (own venv, subprocess) and its client. |
| `settings_store.py` | Load/normalize/save the local settings file (the single source of truth for runtime config). |

### The two-loop orchestrator

`SessionOrchestrator` runs a **producer/consumer** pattern with watermark backpressure:

- **Generator loop (producer)** â€” when the pending buffer drops to or below `LOW_WATERMARK`, it asks the big model for a batch of `HIGH_WATERMARK` turns on a background thread, with adaptive backoff after failures.
- **Display loop (consumer)** â€” pops one item from the buffer every `DISPLAY_INTERVAL` seconds, applies its device command, and records it as "displayed" for the UI to poll. A video turn instead holds the loop until the clip ends (or a safety timeout).

The browser drives the UI by polling `GET /api/poll?since=<index>`, which returns any newly displayed items. Pause/resume/clear act on the shared state under a lock.

### Lifecycle of a turn

1. **Generate** â€” the big connector returns raw text (a JSON list of turn objects).
2. **Parse** â€” `ResponseParser` strips markdown fences, tolerates NDJSON / partial JSON, and yields `Turn` objects with `speech`, `intent`, and `ai_intensity` (clamped to `[0,1]`).
3. **Maybe inject video** â€” with probability `video_chance`, a normal turn is promoted to a `play_video` interlude (only when Stash is configured).
4. **Compile** â€” for a motion turn, `IntentCompiler.compile(intent, intensity)` selects an intensity band and renders a `CompiledCommand` (pattern, speed, depth, base, duration), which becomes the turn's `Commands`.
5. **Record** â€” the turn is appended to `Brain`/`SessionManager` history (used for the "do not repeat" window) and the running `DeviceState`.
6. **Build display item** â€” speech is synthesized via TTS (if enabled), or a Stash clip is resolved for a video turn.
7. **Display** â€” the consumer loop applies the command to the active device and exposes the item to the UI.

### The AI consumer / connectors

`ai_connector.py` defines a `BaseAIConnector` with these concrete subclasses:

- **`GoogleAIConnector`** â€” uses `google-genai` chat sessions; the system prompt is set once via `start_session`, then each turn sends only a small user prompt.
- **`OpenAICompatConnector`** â€” shared client for any OpenAI-compatible `/chat/completions` endpoint, using only the stdlib and maintaining the message history internally, trimmed to a bounded window (`MAX_HISTORY`). Subclasses supply the endpoints plus, where needed, extra request headers (`_extra_headers`) and friendlier messages for provider-specific HTTP (`_http_error_hint`) or transport (`_url_error_hint`) failures:
  - **`GroqAIConnector`** â€” Groq. Translates the Cloudflare 1010 block into an actionable hint.
  - **`OpenRouterAIConnector`** â€” OpenRouter, restricted to zero-cost `:free` models. Two deliberate differences: validation hits `/api/v1/key` rather than `/api/v1/models`, because the models listing is public and answers `200` to an unauthenticated request (it would "validate" any garbage key); and 429/402 responses are rewritten to explain the free-tier quota.
  - **`OllamaAIConnector`** â€” a locally hosted endpoint; see [Local models (Ollama)](#local-models-ollama).

The `Authorization` header is only sent when a key is actually set, so a keyless local endpoint is not handed an empty bearer token.

Only `temperature` and `top_p` are sent to the OpenAI-compatible back ends â€” `top_k` is deliberately omitted, as several free OpenRouter models (Nemotron 3 Ultra among them) reject it.

**OpenRouter free-tier quota.** The free pool allows **20 requests/minute** and **50 requests/day**, rising to **1000/day** once the account has ever purchased $10 of credit. One generation call covers `high_watermark` turns, so at the defaults (10 turns per batch, a 10 s display interval) a session burns roughly 36 calls/hour â€” about 1.4 hours/day on the base allowance. The large reasoning models are also markedly slower than Groq; keep `openrouter_timeout` generous.

All are **stateful** (system prompt sent once per session), expose `validate_api_key()` / `health_check()`, and carry their own `gen_options` (temperature/top-p/top-k) and `timeout`, which the orchestrator pushes from settings via `reconfigure()`. Failed big-model calls are retried up to `big_model_max_retries` times with `big_model_retry_delay` between attempts (interruptible by a stop request).

### Local models (Ollama)

The **Local (Ollama)** settings card points at any server speaking the OpenAI
`/v1/chat/completions` dialect. Ollama is the reference target, but LM Studio,
llama.cpp's `server` and vLLM work unchanged â€” only the base URL differs. Nothing
leaves the machine and there are no rate limits or quotas.

```bash
ollama serve            # or just run the desktop app
ollama pull qwen3:8b
```

Then in **Settings â–¸ Local (Ollama)** set the base URL (default
`http://localhost:11434`), press **Test Connection**, pick a model, and **Save All**.

Three things work differently from the hosted back ends:

- **No API key.** The back end is gated on the base URL instead. The optional key field
  is only for endpoints behind an authenticating gateway (vLLM's `--api-key`, a reverse
  proxy).
- **The base URL is normalised.** A missing scheme is added, and a trailing slash or a
  pasted `/chat/completions` is stripped, with `/v1` appended when absent â€” so
  `localhost:11434`, `http://localhost:11434` and `http://localhost:11434/v1` are all
  the same endpoint. Point it at another machine on the LAN if that is where the GPU is.
- **The model list is discovered, not curated.** A local server offers whatever has been
  pulled onto the box, so **Test Connection** doubles as discovery: it reads
  `GET /v1/models`, caches the result in settings (`ollama_models`), and unlocks the
  dropdowns. Pull a new model and press Test again to pick it up. Validation also fails
  if the *selected* model is not installed, so a typo surfaces at Test time rather than
  mid-session â€” and the list is cached even on that failure, so the dropdown then shows
  you what is actually there.

Because discovery is verbatim, embedding-only models (`nomic-embed-text` and friends)
appear in the list too; picking one will fail at generation time.

**Practical notes.** One generation call has to produce a whole `high_watermark` batch,
which a local model can spend minutes on â€” hence the much larger default
`ollama_timeout` (600 s vs 240 s for the hosted back ends). The system prompt is also
substantial (~11 k characters before examples), so a model running with a small context
window will silently truncate it and produce off-format turns; set Ollama's context
length via `OLLAMA_CONTEXT_LENGTH` or a Modelfile if turns come back unparseable.

### Prompt system

`Brain` is the "creative director"; `PromptBuilder` assembles the actual text:

- **System prompt** â€” persona definition + the patterns block (`PatternLoader.to_prompt_block()`) + state info, sent once at session start.
- **Seed prompt** â€” the first user message: a randomly chosen persona *mood*, *pacing strategy*, and opening pattern, drawn from the seed files.
- **Per-turn prompt** â€” minimal fresh context: any user event, the current device state, a **recent-speech window** (the last `banned_phrase_window` lines) used both to avoid repetition and to surface the user's reactions, plus a persistent **banned-phrases** block (see [User feedback](#user-feedback)).

### User feedback

Every displayed turn carries four reaction buttons â€” đź‘Ť like, âť¤ď¸Ź love, đź‘Ž dislike,
and đźš« ban â€” that let you steer the AI in real time. Clicking a button posts to
`POST /api/feedback {index, reaction}`; the orchestrator maps the display index back to
the matching `Turn` (display and history share one FIFO order). Clicking an active button
again clears it (`clear`/`unban`).

Reactions wire back into the prompt in two ways:

- **Transient (like / love / dislike)** â€” attached to the in-memory `Turn`. While that
  turn stays inside the rolling recent-speech window, its reaction is shown to the model
  in full (unreacted lines stay truncated) with a note to lean into liked/loved styles or
  steer away from disliked ones. The reaction ages out with the turn and dies with the
  session. like/love/dislike are mutually exclusive per turn.
- **Persistent (ban)** â€” the spoken line is written to `~/.config/aimee/banned_phrases.json`
  (`feedback_store.py`) and injected into every per-turn prompt as a hard "never say this
  again" constraint, in this session and all future ones, until un-banned. A ban is
  independent of the transient reaction, so a line can be both disliked *and* banned.

### Intents and pattern translation

There are two related but distinct concepts:

- **Patterns** (`patterns/*.json`) â€” motion primitives the device firmware understands (e.g. `simple_stroke`, `half_n_half`, `deeper`, `stop_n_go`). Each file documents its parameters; they're serialized into the system prompt so the model knows what exists.
- **Intents** (`intents/<name>/*.json`) â€” *narrative* directives the AI emits (`tease`, `build`, `reward`, `settle`, plus the built-in `stop`). Each intent folder contains one JSON file per **intensity band** (e.g. `0.0-0.3.json`, `0.4-0.6.json`, `0.7-1.0.json`).

Compilation (`IntentCompiler`):

1. `stop` is built-in (halts the machine; no band file needed).
2. Otherwise the band whose `intensity_range` contains the (jittered) intensity is selected.
3. The band is *rendered*: its base parameters are taken, then one of its optional `variations` is chosen by weighted probability and merged on top.
4. A repeat-avoidance check re-rolls once with extra jitter if the resulting fingerprint matches a recent one.

The result is a `CompiledCommand` with a **pattern name**, `speed`, `depth`, `base`,
optional `intensity`/`easing`, and `duration_ms`.

When that command reaches the **OSSM** device (`OSSMDevice.apply_ai_commands`), motion
parameters are set first, then the pattern name is mapped to a firmware **slot index**
via `AI_TO_DEVICE_PATTERN_MAP` in `config.py`:

```
stop â†’ -1   simple_stroke â†’ 0   teasing_and_pounding â†’ 1   robo_stroke â†’ 2
half_n_half â†’ 3   deeper â†’ 4   stop_n_go â†’ 5   insist â†’ 6
```

â€” and the device is told `setPattern`/`startPattern`. (This map is intentionally a
fixed constant, since it's tied to firmware slots, not a user preference.)

### Devices

All devices implement `AbstractDevice` (`devices/base.py`): `connect`, `disconnect`,
`send_command`, `emergency_stop`, plus a `DeviceState` and a listener mechanism used to
stream live state to the browser over SSE. A `registry` keeps a single active device and
swaps implementations on request.

- **`OSSMDevice`** â€” connects over **WebSocket** (default `ws://localhost:8888`) or **serial** (auto-detected from a `/dev/â€¦`, `COMâ€¦`, `ttyâ€¦`, or `/tmp/â€¦` address). It reconnects with exponential backoff and forwards raw position messages to listeners. A standalone `device_emulator.py` and a one-click serial-PTY emulator (`socat` + emulator) allow development without hardware.
- **`OSSMBleDevice`** â€” the **unmodified KinkyMakers firmware** (v1.0.x), which has no serial control path at all: its only command surface is the NimBLE GATT service, driven here over `bleak`. AI and pattern modes only â€” the stock streaming mode blocks on every direction reversal, so the funscript path stays on the custom firmware and the Funscript tab is closed for this device.

  Two things make it a separate driver rather than a transport option on `OSSMDevice`. First, entering `strokeEngine` runs `resetSettingsStrokeEngine()` on the device, wiping speed/stroke/depth/sensation â€” so instead of ordering writes around that, the driver holds a *desired* settings dict and re-sends whatever the device has drifted away from, which makes mode changes and reconnects self-healing. Second, the firmware only notifies when its state *fingerprint* changes and position is not part of that fingerprint, so there is no live position to gauge from: the needle is simulated by `devices/stroke_patterns.py` driven from the settings the firmware *reports*, and marked `simulated` in the stream.

  The driver assumes **no physical controller is attached**, so it clears `USE_SPEED_KNOB_AS_LIMIT` on connect and takes full authority over speed â€” the firmware default computes speed as `knob Ă— bleSpeed / 100`, which on a controller-less machine pins it to zero. That write is verified by read-back (`speed_knob_limit_disabled` in the device state), because a silent failure looks exactly like a healthy session in which nothing moves. Speed is also re-asserted if the device reports a value that was not asked for, since a floating knob pin can trip the firmware's `lastSpeedCommandWasFromBLE` reset on its own. The trade-off is that there is no hardware speed cap and no physical stop â€” the encoder long-press lives on the same missing controller â€” so the app's emergency stop is the only one.
- **`CoyoteBLE`** â€” direct BLE control of a DG-Lab Coyote 3.0 via `bleak`, implementing the V3 protocol. Channel strengths are clamped to configurable **soft limits**, and BLE name / frequency / limits are taken from settings (and pushed live to a connected device when saved).
- **`ButtplugDevice`** â€” speaks the Buttplug v3 wire protocol to **Intiface Central** (default `ws://127.0.0.1:12345`) over the `websockets` dependency the app already has, so no vendor-specific code and no extra package. Intiface does its own scanning; the app pushes the resulting toy list to the Setup tab (`GET /api/device/buttplug/devices`, `POST /api/device/buttplug/select`).

  Everything funnels through a single position signal (0 = out, 100 = in), sourced either from the funscript player / manual `moveTo` (**stream mode**) or from the AI session's `(pattern, speed, depth, base, intensity)` (**pattern mode**). Because Buttplug toys have no on-board stroke engine â€” unlike the OSSM board, whose firmware renders patterns itself â€” `devices/stroke_patterns.py` is a percent-space port of the firmware's `pattern.h`, so the same seven patterns feel the same on a Handy as on OSSM. That signal then fans out to whatever the toy actually has: linear axes get sparse `LinearCmd`s with a duration to interpolate over, vibrators get a continuous scalar. Motors take 50â€“100 ms to spin up, so `buttplug_vibe_floor` raises the minimum non-zero vibration to keep fast pulses distinct.

### Stash integration

`stash_client.py` is a dependency-free client for a [Stash](https://stashapp.cc) server:

- **Discovery** â€” resolves the configured tag to an ID, then queries `findScenes` for every scene carrying that tag (`id`, `title`, `interactive`, duration). Interactive scenes are treated as having a funscript. Results are cached until the config changes.
- **Selection** â€” `pick_random_scene(prefer_interactive=True)` chooses a clip, preferring interactive ones so the funscript can drive the device.
- **Video proxying** â€” `GET /api/stash/video/<id>` streams the scene through Flask, forwarding `Range` headers so the browser can seek, and keeping the Stash **API key server-side** (never exposed to the page).
- **Funscript** â€” `fetch_funscript()` pulls the scene's funscript JSON for the `FunscriptPlayer`.
- **SOCKS5** â€” when enabled, all requests tunnel through a SOCKS5 proxy implemented with the stdlib `socket` module (no extra dependency).

During a session, a `play_video` turn (chosen by the model, or injected at rate
`video_chance`) resolves to a random scene; the UI plays the proxied video while its
funscript drives the device, and `POST /api/video/ended` releases the display hold.

### Funscript player

`FunscriptPlayer` parses a funscript (single- or multi-axis), sorts its actions, and
schedules each one with a `threading.Timer`, sending `stream` position commands to the
active device. It supports `start`/`pause`/`resume`/`seek`/`stop`, reports live progress
and the interpolated current position, and has runtime `latency_ms` and `invert` tuning.

### Text-to-speech

`tts.py` wraps [Kokoro](https://github.com/hexgrad/kokoro). `synthesize()` returns an
audio URL plus two timing tracks, and caches results on disk keyed by text+voice+speed
(the cache is versioned, so entries predating a track or the RVC pass are never served
back):

- **Word timings** â€” start/end ms per word, so the UI highlights each word as it is spoken.
- **Visemes** â€” `{t_ms, dur_ms, viseme, weight}` events aligned to the model's own
  per-phoneme durations, folded from misaki's G2P symbols onto the five VRM mouth shapes
  (`aa`/`ih`/`ou`/`ee`/`oh`) plus `sil`. This drives the avatar's mouth.

Voice, speed, and device (`auto`/`cpu`/`cuda`) come from settings via `tts.configure()`;
Kokoro and `soundfile` are imported lazily so the app starts even when TTS isn't
installed. The default voice is a **weighted style-vector blend** (75 % `af_bella` /
25 % `af_nicole`) baked into `RVC/voices/bella75_nicole25.pt` â€” Kokoro's comma syntax
only averages voices evenly, so an uneven mix has to be saved to a `.pt`, which
`load_single_voice()` accepts by path. At speed `0.85` this gives the slower, breathier
delivery the RVC pass expects. Without that file present, the default falls back to
plain `af_heart`.

### RVC voice conversion

Kokoro fixes *what* is said and *when*; RVC fixes *who* it sounds like.
`rvc_client.py` runs the converted-timbre pass over each utterance before it is served.

The important property is that RVC is **frame-synchronous** â€” one input frame maps to
one output frame, so converted audio has the same duration as its input (within a couple
of ~10 ms frames). That is what lets `tts.py` keep Kokoro's word timings and viseme track
untouched instead of realigning them; any pass that changed length would desync both the
word highlight and the avatar's mouth.

[Applio](https://github.com/IAHispano/Applio) needs its own virtualenv (numpy 2.x,
`faiss`, `torchcrepe`) that cannot be merged with this app's, so conversion happens in a
**persistent worker subprocess** (`rvc_worker.py`) driven over line-delimited JSON on
stdin/stdout. It is long-lived rather than one CLI call per line because a fresh
invocation costs ~17 s of interpreter start plus model load, and Applio rebuilds and
discards the RMVPE pitch predictor on *every* conversion (~2.0â€“2.3 s). Hoisting both
takes a short utterance from ~2.4 s to ~0.2â€“0.4 s.

Failure is non-fatal: if RVC is unavailable, fails to start, or errors on a line, the
caller falls back to plain Kokoro audio rather than losing speech.

> The client module must be named `rvc_client.py`, **not** `rvc.py` â€” Applio's own
> top-level package is called `rvc` and ships without an `__init__.py`, so a module named
> `rvc.py` anywhere on `sys.path` silently wins that import and breaks the worker.

RVC is configured from `config.py` / the settings file only (there is no Settings-tab
card): `rvc_enabled`, `rvc_pitch` (clamped to Â±6 semitones), `rvc_index_rate`, plus the
`RVC_APPLIO_DIR` / `RVC_PYTHON` / `RVC_MODEL` / `RVC_INDEX` paths. It is disabled in
effect when those paths don't exist.

### Speaking avatar

The AI tab renders a [VRM](https://vrm.dev/) model via vendored **three.js** and
**three-vrm** (`static/vendor/`, wired up with an importmap in `index.html`).
`static/js/avatar.js` loads as an ES module and publishes `window.Avatar` for `ai.js` to
drive with `speak(visemes, clockFn)` / `stopSpeaking()`.

The mouth is driven from the viseme track, but sampled against **the audio element's own
`currentTime`** rather than a wall clock â€” so pausing, resuming, or a stalled buffer
never drifts the lip-sync. Between lines the avatar has idle life: breathing, blinking,
looking around, and a gentle sway. Viseme weights are eased with time constants well
under a typical phoneme (30â€“100 ms), otherwise the mouth never reaches a shape before the
next one replaces it and the avatar reads as motionless.

The model itself is **not committed** â€” VRM files carry licence terms in their metadata
and VRoid Hub models are commonly `redistribution=disallow`. Drop your own at
`static/models/avatar.glb`; see [`static/models/README.md`](static/models/README.md) for
how to read a model's licence and for the per-model mouth-openness tuning knobs
(`VISEME_GAIN`, `VISEME_SCALE`). Without a model the avatar panel simply stays empty and
everything else works.

---

## Settings

Runtime configuration lives in `~/.config/aimee/settings.json`, managed by
`settings_store.py`. `config.py` provides the defaults (each overridable by an
environment variable); saved settings then override those, and values are
**range-clamped and normalized** on save.

The **Settings tab** edits everything through one **global Save All** button with an
unsaved-changes indicator. Service cards (Google, Groq, OpenRouter, Local/Ollama, Stash)
additionally have a
**Test Connection** button that validates just that service and updates the status panel
on the right â€” saving stays fast and never blocks on the network, while tests own
connectivity checks. Changing a credential resets that service's stored validation to
"pending".

Settings categories: **Google AI**, **Groq AI**, **OpenRouter**, **Local (Ollama)** (base URL,
optional key, discovered model), **Generation** (temperature, top-p,
top-k, timeouts, retries), **Session & Pacing** (turns, watermarks,
display interval, generator sleep, banned-phrase window), **Text-to-Speech** (enable,
voice, speed, device), **Stash** (enable + interlude chance, URL, key, tag, SOCKS5),
**Device** (default WS URL, Coyote BLE name + soft limits + frequency, Intiface
WebSocket URL + vibration floor), and **Prompt Files**.

RVC settings (`rvc_enabled`, `rvc_pitch`, `rvc_index_rate`) are normalized and persisted
like everything else but have no Settings-tab card â€” edit them in the settings file or
via environment variables.

---

## Language support

The system **automatically discovers available languages** by scanning the
`prompts/` directory for valid ISO 639-1 language codes (2-letter lowercase)
that contain the required prompt files (`full_prompt.txt` or `system_prompt.txt`).

Supported languages (built-in):
- `en` â€” English
- `cs` â€” ÄŚeĹˇtina (Czech)
- `de` â€” Deutsch (German)

**Adding a new language:**
1. Create a directory `prompts/{code}/` (e.g., `prompts/fr/`)
2. Add the required files:
   - `full_prompt.txt` â€” main system prompt
   - `system_prompt.txt` â€” legacy prompt
   - `devices/generic.txt` â€” generic device profile
   - `seeds/persona_moods.txt` â€” at least one mood
   - `seeds/pacing_strategies.txt` â€” at least one strategy
   - `tasks/user_turn_task.txt` â€” task template with `{n_turns}`
3. Optional: add examples in `examples/big/`, device-specific profiles in `devices/`
4. Restart or reload settings â€” the language appears automatically in the
   Settings dropdown

No code changes required!

---

## Prompt storage

Prompts live under `prompts/` in a three-layer hierarchy:

```
prompts/
â”śâ”€â”€ base/              # immutable source files (shipped with app)
â”śâ”€â”€ current/           # editable overrides (user uploads)
â””â”€â”€ {lang}/            # language-specific prompts (en, cs, de, etc.)
    â”śâ”€â”€ full_prompt.txt
    â”śâ”€â”€ system_prompt.txt
    â”śâ”€â”€ devices/
    â”‚   â”śâ”€â”€ generic.txt
    â”‚   â”śâ”€â”€ ossm.txt
    â”‚   â”śâ”€â”€ coyote.txt
    â”‚   â”śâ”€â”€ buttplug.txt
    â”‚   â””â”€â”€ none.txt
    â”śâ”€â”€ examples/
    â”‚   â””â”€â”€ big/
    â”śâ”€â”€ seeds/
    â”‚   â”śâ”€â”€ persona_moods.txt
    â”‚   â””â”€â”€ pacing_strategies.txt
    â”śâ”€â”€ tasks/
    â”‚   â””â”€â”€ user_turn_task.txt
    â”śâ”€â”€ wordlist.txt
    â””â”€â”€ traits.txt
```

Resolution order (first match wins):
1. `prompts/current/{lang}/...` â€” user overrides
2. `prompts/{lang}/...` â€” language-specific base files
3. `prompts/base/...` â€” fallback base files (English)

When a prompt is read, `prompt_store.py` checks this hierarchy. Editing
prompts reloads them live via `orchestrator.reload_prompts()`.

The Settings tab can download the resolved file, upload an override, or
**Revert** (delete all `current/` overrides) to return to the base versions.

---

## Authoring intents and patterns

**Add a motion pattern:** drop a `patterns/<name>.json` describing the pattern (it gets
serialized into the system prompt). If the device firmware needs a slot for it, add the
name to `AI_TO_DEVICE_PATTERN_MAP` in `config.py`.

**Add an intent:** create `intents/<intent>/` and one JSON file per intensity band. A
band looks like:

```json
{
  "name": "tease_hard",
  "description": "Harder, but still teasing.",
  "intensity_range": [0.7, 1.0],
  "pattern": "simple_stroke",
  "speed": 20,
  "depth": 30,
  "base": 0,
  "duration_ms": 6000,
  "easing": "sine_in_out",
  "variations": [
    { "probability": 0.5, "pattern": "half_n_half", "speed": 10, "depth": 40 },
    { "probability": 0.3, "pattern": "stop_n_go",  "speed": 30, "depth": 20, "intensity": 50 },
    { "probability": 0.2, "speed": 5, "depth": 40 }
  ]
}
```

`intensity_range` is required; `variations` are optional and chosen by weighted
probability and merged over the band's base parameters. Intents reload live (`reload()`),
and the model only emits intents that have band files, so keep the prompt's intent list
in sync with what's on disk.

---

## HTTP API

Selected endpoints (see `routes.py` for the full set):

**Session**
| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/start` | Start a session (`n_turns`, `persona`, `pacing`, `model`). |
| `POST` | `/api/pause` Â· `/api/resume` Â· `/api/clear` | Session controls. |
| `GET`  | `/api/poll?since=<n>` | Fetch newly displayed turns. |
| `POST` | `/api/feedback` | React to a displayed turn (`index`, `reaction` = `like`/`love`/`dislike`/`clear`/`ban`/`unban`). |
| `POST` | `/api/video/ended` | Signal the on-screen clip finished. |
| `GET`  | `/api/health` | Big-model health + orchestrator status. |

**Settings & prompts**
| Method | Path | Purpose |
|--------|------|---------|
| `GET` / `POST` | `/api/settings` | Read all settings / save all settings. |
| `POST` | `/api/settings/test/<google\|groq\|openrouter\|ollama\|stash>` | Validate one service. `ollama` also returns the discovered `models` list. |
| `GET` / `POST` | `/api/prompts/<name>` | Download / upload an override. |
| `POST` | `/api/prompts/revert` | Delete all overrides. |
| `GET`  | `/api/intents` | List intents and intensity coverage. |

**Devices**
| Method | Path | Purpose |
|--------|------|---------|
| `GET` / `POST` | `/api/device/types` Â· `/api/device/set` | List / switch device type. |
| `POST` | `/api/device/connect` Â· `/api/device/disconnect` Â· `/api/device/home` | Connection control. |
| `GET`  | `/api/device/state` Â· `/api/device/stream` | State snapshot / live SSE stream. |
| `POST` | `/api/device/command` | Send a raw command dict. |
| `POST` | `/api/device/serial_emulator/start` Â· `/stop` | Local PTY + emulator. |
| `GET`  | `/api/ossm_ble/scan` | Scan for stock-firmware OSSM machines over BLE. |
| `GET` / `POST` | `/api/coyote/scan` Â· `/api/coyote/command` | Coyote BLE scan / command. |
| `GET` / `POST` | `/api/device/buttplug/devices` Â· `/select` | List Intiface toys / choose the active one. |

**Media**
| Method | Path | Purpose |
|--------|------|---------|
| `GET`  | `/api/stash/scenes` | List tagged scenes (`?refresh=1` to force). |
| `POST` | `/api/stash/funscript/<id>` | Load a scene's funscript into the player. |
| `GET`  | `/api/stash/video/<id>` | Proxy a scene's video stream (Range-aware). |
| `POST` | `/api/funscript/upload` Â· `/play` Â· `/load` Â· `/start` Â· `/pause` Â· `/resume` Â· `/seek` Â· `/stop` | Funscript playback. |
| `GET`  | `/api/funscript/status` Â· `/list` Â· `/videos` | Player status / file lists. |
| `POST` | `/api/tts/synthesize` Â· `/clear` | TTS synth (audio + word timings + visemes) / cache clear. |
| `GET`  | `/api/tts/audio/<key>` Â· `/api/tts/cache` | Fetch cached audio / inspect the cache. |
| `GET` / `POST` | `/api/custom_patterns` Â· `/api/custom_patterns/<name>` | List / read / save user patterns. |

---

## Project structure

```text
AIMO/
â”śâ”€â”€ main.py                 # Entry point
â”śâ”€â”€ app_factory.py          # Flask app factory (logging, routes, default device)
â”śâ”€â”€ routes.py               # All HTTP routes; owns the orchestrator + funscript player
â”śâ”€â”€ config.py               # Central defaults (env-overridable); patternâ†’slot map
â”śâ”€â”€ settings_store.py       # Local settings load / normalize / save
â”śâ”€â”€ orchestrator.py         # Producer/consumer loops + session lifecycle
â”śâ”€â”€ ai_connector.py         # Google, Groq, OpenRouter & local/Ollama stateful chat connectors
â”śâ”€â”€ brain.py                # Session/creative coordinator
â”śâ”€â”€ prompt_builder.py       # System / seed / per-turn prompt construction
â”śâ”€â”€ prompt_store.py         # base/current prompt resolution
â”śâ”€â”€ response_parser.py      # Raw model text â†’ Turn objects
â”śâ”€â”€ intent_compiler.py      # (intent, intensity) â†’ CompiledCommand
â”śâ”€â”€ pattern_loader.py       # Loads patterns/*.json
â”śâ”€â”€ session_manager.py      # In-memory turns + effective device state
â”śâ”€â”€ feedback_store.py       # Persistent banned-phrase store (cross-session feedback)
â”śâ”€â”€ stash_client.py         # Stash GraphQL/media client (+ stdlib SOCKS5)
â”śâ”€â”€ funscript_player.py     # Funscript scheduling/playback
â”śâ”€â”€ tts.py                  # Kokoro / Piper / Breeze TTS with word timing + visemes + cache
â”śâ”€â”€ rvc_client.py           # Client for the RVC worker (must NOT be named rvc.py)
â”śâ”€â”€ rvc_worker.py           # Persistent RVC voice-conversion worker (Applio venv)
â”śâ”€â”€ device_bridge.py        # Legacy accessor â†’ registry singleton
â”śâ”€â”€ device_emulator.py      # Standalone OSSM firmware emulator
â”śâ”€â”€ heart_rate_sensor.py    # Standalone BLE heart-rate experiment (not wired into the app)
â”śâ”€â”€ devices/
â”‚   â”śâ”€â”€ base.py             # AbstractDevice + DeviceState
â”‚   â”śâ”€â”€ ossm.py             # OSSM, custom firmware (WebSocket / serial)
â”‚   â”śâ”€â”€ ossm_ble.py         # OSSM, stock KinkyMakers firmware (BLE)
â”‚   â”śâ”€â”€ coyote_ble.py       # Coyote 3.0 (BLE)
â”‚   â”śâ”€â”€ buttplug.py         # Buttplug v3 client â†’ Intiface Central
â”‚   â”śâ”€â”€ stroke_patterns.py  # Percent-space port of the OSSM firmware patterns
â”‚   â””â”€â”€ registry.py         # Active-device factory/singleton
â”śâ”€â”€ intents/                # <intent>/<intensity-band>.json
â”śâ”€â”€ patterns/               # Motion patterns + custom/ and funscripts/ + videos/
â”śâ”€â”€ prompts/{base,current,catalog,en,cs,de}/
â”śâ”€â”€ templates/              # index.html + tab_*.html partials
â”śâ”€â”€ static/
â”‚   â”śâ”€â”€ css/, js/           # UI styles and per-tab scripts (incl. avatar.js)
â”‚   â”śâ”€â”€ vendor/             # Vendored three.js + three-vrm
â”‚   â””â”€â”€ models/             # avatar.glb goes here (not committed â€” see its README)
â”śâ”€â”€ RVC/                    # Applio checkout, trained voice model, blended voices
â””â”€â”€ logs/                   # API response logs
```

---

## Configuration reference

Every value below is an environment-variable default in `config.py`; most are also
editable at runtime from the Settings tab (which persists to
`~/.config/aimee/settings.json`).

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_MODEL` / `GROQ_MODEL` / `OPENROUTER_MODEL` | Default model per provider | `gemma-4-31b-it` / `openai/gpt-oss-120b` / `nvidia/nemotron-3-ultra-550b-a55b:free` |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` / `OLLAMA_API_KEY` | Local OpenAI-compatible endpoint (key optional) | `http://localhost:11434` / _(none)_ / _(none)_ |
| `GEN_TEMPERATURE` / `GEN_TOP_P` / `GEN_TOP_K` | Generation sampling | `1.2` / `0.90` / `60` |
| `GOOGLE_TIMEOUT` / `GROQ_TIMEOUT` / `OPENROUTER_TIMEOUT` | API timeouts (s) | `240` / `240` / `240` |
| `OLLAMA_TIMEOUT` | Local endpoint timeout (s) â€” a local batch is slow | `600` |
| `BIG_MAX_RETRIES` / `BIG_RETRY_DELAY` | Big-model retry policy | `3` / `30` |
| `DEFAULT_TURNS` | Default session length | `5` |
| `BANNED_PHRASE_WINDOW` | Recent lines fed back as "do not repeat" | `20` |
| `VIDEO_CHANCE` | Per-turn chance of a video interlude | `0.10` |
| `KOKORO_VOICE` / `KOKORO_SPEED` / `KOKORO_DEVICE` | TTS voice / speed / device | blended `.pt` if present, else `af_heart` / `0.85` / `auto` |
| `RVC_ENABLED` | Run the RVC timbre pass after Kokoro | `true` |
| `RVC_APPLIO_DIR` / `RVC_PYTHON` | Applio checkout and its venv interpreter | `RVC/Applio` / `RVC/Applio/.venv/bin/python` |
| `RVC_MODEL` / `RVC_INDEX` | Trained voice model + FAISS index | `RVC/lux/lux_300e_4800s.pth` / `RVC/lux/lux.index` |
| `RVC_PITCH` / `RVC_INDEX_RATE` / `RVC_PROTECT` | Semitone shift (Â±6) / index blend / consonant protect | `0` / `0.7` / `0.33` |
| `STASH_URL` / `STASH_API_KEY` / `STASH_TAG` | Stash server, key, playable tag | `""` / `""` / `playable` |
| `STASH_VIDEO_ENABLED` | Allow video interludes | `true` |
| `STASH_PROXY_ENABLED` / `STASH_PROXY_ADDRESS` | SOCKS5 tunnel | `false` / `""` |
| `DEVICE_WS_URL` | Default OSSM WebSocket URL | `ws://localhost:8888` |
| `COYOTE_BLE_NAME` | Coyote BLE advertised name | `47L121000` |
| `COYOTE_SOFT_LIMIT_A` / `_B` | Channel strength caps | `100` / `100` |
| `COYOTE_DEFAULT_FREQ_MS` | Coyote pulse frequency (ms) | `100` |
| `BUTTPLUG_WS_URL` | Intiface Central WebSocket server | `ws://127.0.0.1:12345` |
| `BUTTPLUG_VIBE_FLOOR` | Minimum vibration for a non-zero position (0â€“0.9) | `0.0` |
| `FLASK_HOST` / `FLASK_PORT` / `FLASK_DEBUG` | Server bind/port/debug | `0.0.0.0` / `5000` / `true` |
| `LOG_LEVEL` | Root log level | `INFO` |

Watermark/timing internals (`DISPLAY_INTERVAL`, `LOW_WATERMARK`, `HIGH_WATERMARK`,
`GENERATOR_SLEEP`) are settable from the Settings tab as well.

API keys are never committed to source â€” they live only in the local settings file.

---

## Dependencies

`requirements.txt` (bundled into the prebuilt binaries):

- **Core** â€” `Flask`, `google-genai`, `websockets`, `pyserial`.
- **Coyote BLE** â€” `bleak`.

`requirements-tts.txt` (**source-only**, not bundled â€” too large because of PyTorch):

- **Local TTS (Kokoro)** â€” `kokoro`, `misaki[en]`, `soundfile`, `numpy`.

Everything is **lazy-loaded**: the app starts and runs even if an optional package is
missing, and a feature that needs one surfaces a clear error only when first used (TTS, for
instance, reports as unavailable in the prebuilt binary). A few more extras remain
install-as-needed:

- **Groq / OpenRouter / local (Ollama)** â€” none beyond the stdlib (all use `urllib`).
  A local endpoint additionally needs the server itself running (e.g. `ollama serve`).
- **Buttplug/Intiface** â€” none beyond `websockets` (already core); needs
  [Intiface Central](https://intiface.com/central/) running with its server enabled.
- **RVC voice conversion** â€” an [Applio](https://github.com/IAHispano/Applio) checkout
  under `RVC/` **with its own virtualenv**, deliberately never merged into this app's
  environment (it needs numpy 2.x, `faiss`, `torchcrepe`). Absent or broken, TTS silently
  falls back to plain Kokoro audio.
- **Speaking avatar** â€” no Python dependency; three.js and three-vrm are vendored under
  `static/vendor/`. Supply your own `static/models/avatar.glb`.
- **Heart-rate sensor** â€” `pynput` (for the standalone heart-rate experiment).
- **Serial emulator** â€” the `socat` system package (Linux/macOS; used by the one-click
  PTY emulator on the Setup tab).




