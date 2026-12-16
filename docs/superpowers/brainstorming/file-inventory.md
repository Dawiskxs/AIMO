# AIMO Repository File Inventory

> Generated via brainstorming skill - comprehensive file catalog for the AIMO project

---

## Root Configuration Files

| File | Description |
|------|-------------|
| `.gitignore` | Git ignore patterns for Python, build artifacts, IDE files |
| `README.md` | Project overview, setup instructions, usage guide |
| `requirements.txt` | Core Python dependencies |
| `requirements-tts.txt` | TTS-specific dependencies (kokoro, piper, piper-tts, misaki, etc.) |
| `aimo.spec` | PyInstaller spec file for building standalone Windows executable |
| `settings.json` | Runtime settings (user preferences, device configs) |
| `save_voices.py` | Utility script for saving/managing TTS voice files |

---

## Core Application Files

| File | Description |
|------|-------------|
| `main.py` | Application entry point - Flask + webview launcher, frozen detection, device emulator subcommand |
| `app_factory.py` | Flask app factory - creates and configures the web application |
| `config.py` | Central configuration - path resolution (RESOURCE_DIR/DATA_DIR), frozen detection, prompt/pattern/template/static dirs, device prompt mapping |
| `orchestrator.py` | Main orchestration logic - coordinates AI responses, TTS synthesis, device commands, session management |
| `brain.py` | AI brain logic - conversation state, context management, response generation |
| `ai_connector.py` | AI model connector - interfaces with LLMs (Google GenAI, local models) |
| `routes.py` | Flask API routes - TTS, device control, session management, settings, patterns |
| `session_manager.py` | Session lifecycle management - persistence, history, state |
| `prompt_builder.py` | Builds prompts from templates, seeds, device blocks, examples |
| `prompt_store.py` | Prompt persistence and retrieval |
| `settings_store.py` | User settings persistence (JSON-based) |
| `pattern_loader.py` | Loads motion patterns from JSON files |
| `feedback_store.py` | User feedback storage |
| `stash_client.py` | Stash API client for content fetching |
| `response_parser.py` | Parses AI responses into structured commands |
| `rvc_client.py` | RVC (Real-time Voice Conversion) client for voice timbre conversion |
| `rvc_worker.py` | Background worker for RVC processing |
| `device_bridge.py` | Bridge between orchestration and device drivers |
| `device_emulator.py` | Device emulator for testing without hardware |
| `funscript_player.py` | Funscript playback engine |
| `heart_rate_sensor.py` | Heart rate sensor integration (BLE) |
| `intent_compiler.py` | Compiles intent definitions to executable format |
| `save_voices.py` | Voice management utility |

---

## Device Drivers (`devices/`)

| File | Description |
|------|-------------|
| `devices/__init__.py` | Device registry exports |
| `devices/registry.py` | Device type registry - maps type IDs to driver classes |
| `devices/base.py` | Base device class - common interface for all devices |
| `devices/ossm.py` | OSSM (Open Source Sex Machine) device driver - serial/USB |
| `devices/ossm_ble.py` | OSSM BLE driver - Bluetooth Low Energy implementation |
| `devices/coyote_ble.py` | Coyote device BLE driver |
| `devices/buttplug.py` | Buttplug.io generic device driver |
| `devices/coyote_ble.py` | Coyote BLE device driver |
| `devices/none_device.py` | Null device for testing/no hardware |
| `devices/stroke_patterns.py` | Stroke pattern definitions and utilities |

---

## TTS System (`tts.py`)

**Main TTS Module** - Multi-backend text-to-speech with:
- **Kokoro** - Neural TTS (primary), uses spaCy for tokenization
- **Piper** - Lightweight neural TTS, uses espeak-ng for phonemization
- **Breeze** - Qwen-TTS based, supports multiple speakers

Key features:
- Word-level timestamp extraction for lip-sync
- Viseme generation for avatar animation
- Audio caching with deterministic keys
- RVC voice conversion support
- Language detection (EN/CS)
- Frozen build support (SPACY_DATA, ESPEAK_LIBRARY setup)

---

## Prompts (`prompts/`)

| Folder | Description |
|--------|-------------|
| `prompts/base/` | Base English prompts - devices/, examples/, seeds/, tasks/, full_prompt.txt, system_prompt.txt, traits.txt, wordlist.txt, state_info.txt |
| `prompts/en/` | English language prompts (full mirror of base/) |
| `prompts/de/` | German language prompts (full mirror of base/) |
| `prompts/cs/` | Czech language prompts (full mirror of base/) |
| `prompts/catalog/` | Prompt catalog/index (README.txt) |
| `prompts/base/devices/` | Device-specific prompt blocks (ossm.txt, coyote.txt, buttplug.txt, generic.txt, none.txt) |

---

## Intents (`intents/`)

| Folder | Description |
|--------|-------------|
| `intents/build/` | Build phase intents (0.0-0.3, 0.4-0.6, 0.7-1.0) |
| `intents/reward/` | Reward phase intents |
| `intents/settle/` | Settle phase intents |
| `intents/tease/` | Tease phase intents |
| `intents/stop/` | Stop intent (0.0-1.0) |

---

## Patterns (`patterns/`)

| File | Description |
|------|-------------|
| `patterns/custom/*.json` | Custom patterns (Deep Wiggle, Regular, Slow Hammer, Wave) |
| `patterns/*.json` | Built-in patterns (deeper, half_n_half, insist, robo_stroke, simple_stroke, stop_n_go, teasing_and_pounding) |

---

## Templates (`templates/`)

| File | Description |
|------|-------------|
| `templates/index.html` | Main HTML template |
| `templates/tab_*.html` | Tab templates (ai, custom, funscript, manual, settings, setup) |
| `templates/block_device_gauge.html` | Device gauge component |

---

## Static Assets (`static/`)

| Folder | Description |
|--------|-------------|
| `static/css/style.css` | Main stylesheet |
| `static/js/*.js` | Frontend JavaScript modules (app.js, ai.js, avatar.js, custom.js, funscript.js, manual.js, settings.js, setup.js) |
| `static/models/public.vrm` | Default VRM avatar model |
| `static/vendor/three/` | Three.js library and addons (OrbitControls, GLTFLoader, etc.) |
| `static/vendor/three-vrm/` | Three.js VRM loader |

---

## Build System

| File | Description |
|------|-------------|
| `aimo.spec` | PyInstaller spec - collect_all for all modules, piper/espeak/phonemizer, spaCy model |
| `build/nuitka/build_exe.py` | Build script - runs PyInstaller, bundles SoX, spaCy model, fixes python.exe |

---

## Tests (`tests/`)

| File | Description |
|------|-------------|
| `tests/conftest.py` | Pytest configuration and fixtures |
| `tests/fake_bleak.py` | Mock BLE for testing |
| `tests/test_ossm_ble.py` | OSSM BLE protocol tests |
| `tests/test_spacy_data_early.py` | Tests SPACY_DATA setup in frozen builds |
| `tests/test_kokoro_pipeline_frozen.py` | Tests spaCy model registration in frozen builds |
| `tests/test_espeak_data_bundled.py` | Tests espeak-ng data collection in spec |
| `tests/test_kokoro_pipeline_frozen.py` | Kokoro pipeline frozen tests |

---

## Documentation & Planning

| Folder | Description |
|--------|-------------|
| `docs/superpowers/plans/` | Implementation plans (TTs fixes, BreezeTTS integration) |
| `docs/superpowers/sdd/` | SDD workspace for plan execution |
| `.superpowers/sdd/` | SDD progress ledgers |

---

## Build Artifacts (Untracked/Generated)

| Folder | Description |
|--------|-------------|
| `dist_nuitka/` | Nuitka/PyInstaller build output (SoX, python.exe) |
| `.pytest_cache/` | Pytest cache |
| `.venv/` | Virtual environment |
| `.superpowers/` | SDD workspace data |

---

## Summary Statistics

| Category | File Count |
|----------|------------|
| Core Python modules | 25 |
| Device drivers | 10 |
| Prompt files (base/en/de/cs) | 58 |
| Intent definitions | 13 |
| Pattern files | 10 |
| Templates | 8 |
| Static assets | 12 |
| Tests | 7 |
| Build/config | 6 |
| Documentation/plans | 3 |
| **Total tracked** | **~152** |