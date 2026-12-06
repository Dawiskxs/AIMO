# AIMO Executable TTS Backend Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix remaining issues in the AIMO PyInstaller executable so that all three TTS backends (Kokoro, Piper, Breeze) work correctly after installation.

**Architecture:** The executable is built with PyInstaller in onedir mode using a `.spec` file. The remaining issues are: (1) spaCy model loading in frozen builds - SPACY_DATA needs to be set earlier and config.cfg must be accessible, (2) Kokoro TTS synthesis crashes because spaCy model isn't found at synthesis time, (3) Piper TTS fails due to missing espeak-ng data files (phontab), (4) Need end-to-end verification of all backends.

**Tech Stack:** PyInstaller 6.x, Python 3.14, spaCy 3.8, Kokoro TTS, Piper TTS, Breeze TTS, misaki, espeak-ng

**Spec:** This plan implements fixes based on the checkpoint summary and codebase analysis in `docs/superpowers/checkpoints/001-fixing-aimo-executable-build-i.md`

## Global Constraints

- Python 3.14 (PyInstaller creates python.exe as directory - must fix)
- PyInstaller onedir mode: dist/AIMO/ with _internal/ for bundled packages
- spaCy model structure: Package dir (with __init__.py) contains en_core_web_sm-3.8.0/ data subdirectory with config.cfg, vocab, tokenizer
- SPACY_DATA env var must point to parent directory of model package (e.g., _internal/), not the model dir itself
- IS_FROZEN detection via sys.frozen and sys._MEIPASS
- Spec file collect_all() automatically adds modules, data files, and binaries for a package
- Kokoro TTS internally uses spaCy for tokenization, requires en_core_web_sm model
- Piper TTS requires espeak-ng data files (phontab) which are not being bundled
- All changes must preserve existing working build process

## Review Focus

| Input / Condition | Expected Behavior |
|-------------------|-------------------|
| Kokoro TTS synthesis request in frozen exe | Successfully generates audio without spaCy model not found error |
| Piper TTS synthesis request in frozen exe | Successfully generates audio without phontab/espeak-ng data missing error |
| Breeze TTS synthesis request in frozen exe | Successfully generates audio (should work if models bundled) |
| Application startup in frozen exe | SPACY_DATA set correctly before any TTS backend initialization |
| spaCy model load in frozen exe | config.cfg accessible, vocab/tokenizer load without warnings |

---

### Task 1: Set SPACY_DATA Earlier at Application Startup

**Files:**
- Modify: `tts.py:1-50` (module-level initialization)
- Modify: `config.py:1-30` (APP_DIR/RESOURCE_DIR resolution)

**Interfaces:**
- Consumes: None (runs at import time)
- Produces: SPACY_DATA environment variable set before any spaCy/Kokoro usage

- [ ] **Step 1: Write the failing test**

```python
# Test: SPACY_DATA is set correctly at import time in frozen mode
import os
import sys
sys.frozen = True
sys._MEIPASS = "/fake/_MEIPASS"
from tts import IS_FROZEN, SPACY_DATA_DIR
assert os.environ.get("SPACY_DATA") == "/fake/_MEIPASS/_internal"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_spacy_data_early.py -v`
Expected: FAIL with "SPACY_DATA not set" or import error

- [ ] **Step 3: Implement early SPACY_DATA setup in `tts.py` module-level**

Add at module level (before any spaCy imports):
```python
# Early SPACY_DATA setup for frozen builds - MUST run before any spaCy import
if getattr(sys, "frozen", False):
    import os
    from pathlib import Path
    app_dir = Path(sys.executable).resolve().parent
    spacy_data_dir = app_dir / "_internal"
    if spacy_data_dir.exists():
        os.environ.setdefault("SPACY_DATA", str(spacy_data_dir))
```

Also add `IS_FROZEN = getattr(sys, "frozen", False)` constant at module top.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_spacy_data_early.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tts.py
git commit -m "fix: set SPACY_DATA early at module import for frozen builds"
```

---

### Task 2: Fix spaCy Model Loading in _get_kokoro_pipeline()

**Files:**
- Modify: `tts.py:280-330` (_get_kokoro_pipeline function)

**Interfaces:**
- Consumes: IS_FROZEN constant, APP_DIR from config
- Produces: Kokoro pipeline initialized with working spaCy model

- [ ] **Step 1: Write the failing test**

```python
# Test: _get_kokoro_pipeline works in frozen mode with bundled spaCy model
from tts import _get_kokoro_pipeline
pipeline = _get_kokoro_pipeline("en")
assert pipeline is not None
assert hasattr(pipeline, '__call__')  # pipeline is callable
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_kokoro_pipeline_frozen.py -v`
Expected: FAIL with spaCy model not found error

- [ ] **Step 3: Implement robust spaCy model loading in `_get_kokoro_pipeline()`**

Replace the IS_FROZEN block with:
```python
if IS_FROZEN:
    import spacy
    import spacy.util
    from config import APP_DIR
    
    # SPACY_DATA already set at module import, but double-check
    spacy_data_dir = APP_DIR / "_internal"
    spacy_model_dir = spacy_data_dir / "en_core_web_sm"
    
    if spacy_model_dir.exists():
        # Explicitly load to register the model
        try:
            nlp = spacy.load(str(spacy_model_dir))
            # Ensure it's registered in spacy's model registry
            spacy.util._ensure_installed("en_core_web_sm")
        except Exception as e:
            log.warning("Failed to preload spaCy model: %s", e)
    else:
        log.error("spaCy model directory not found at %s", spacy_model_dir)
```

Also simplify: remove duplicate SPACY_DATA setting since it's done at module import.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_kokoro_pipeline_frozen.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tts.py
git commit -m "fix: robust spaCy model loading in _get_kokoro_pipeline for frozen builds"
```

---

### Task 3: Add espeak-ng Data Collection to PyInstaller Spec

**Files:**
- Modify: `AIMO.spec:1-80` (add collect_all for espeak-ng related packages)

**Interfaces:**
- Consumes: PyInstaller spec file structure
- Produces: espeak-ng data files (phontab, etc.) bundled in _internal/

- [ ] **Step 1: Write the failing test**

```python
# Test: espeak-ng data files are present in PyInstaller build
import os
import sys
# Simulate frozen environment
sys.frozen = True
sys._MEIPASS = "/fake/_MEIPASS"
# Check that phontab exists in the expected location
from piper.phonemize_espeak import ESPEAK_DATA_PATH
assert os.path.exists(os.path.join(ESPEAK_DATA_PATH, "phontab"))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_espeak_data_bundled.py -v`
Expected: FAIL with phontab not found

- [ ] **Step 3: Add espeak-ng and related package collection to `AIMO.spec`**

Add after existing collect_all calls:
```python
tmp_ret = collect_all('espeak')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('espeakng_loader')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('phonemizer')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
```

Also ensure misaki.espeak is collected (already present).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_espeak_data_bundled.py -v`
Expected: PASS (after rebuild)

- [ ] **Step 5: Commit**

```bash
git add AIMO.spec
git commit -m "fix: add espeak-ng data collection to PyInstaller spec for Piper TTS"
```

---

### Task 4: Fix Kokoro Synthesis Crash - Debug and Fix Model Lookup

**Files:**
- Modify: `tts.py:500-580` (_synthesize_kokoro function)
- May need to modify: `_get_kokoro_pipeline()` to ensure model is properly registered

**Interfaces:**
- Consumes: Working _get_kokoro_pipeline()
- Produces: Successful audio synthesis without spaCy model lookup errors

- [ ] **Step 1: Write the failing test**

```python
# Test: Kokoro synthesis works end-to-end in frozen mode
from tts import synthesize, TTS_BACKEND
TTS_BACKEND = "kokoro"
result = synthesize("Hello world", language="en")
assert result["audio_path"] is not None
assert result["duration_ms"] > 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_kokoro_synthesis_frozen.py -v`
Expected: FAIL with specific error (likely spaCy model not found at synthesis time)

- [ ] **Step 3: Debug and fix the synthesis crash**

The issue is likely that Kokoro's KPipeline internally tries to load spaCy model by name "en_core_web_sm" at synthesis time, not at pipeline creation. Add explicit model registration:

```python
# In _get_kokoro_pipeline(), after loading the model:
if IS_FROZEN:
    import spacy
    import spacy.util
    # Force register the model so Kokoro can find it by name
    spacy.util._ensure_installed("en_core_web_sm")
    # Also add to spacy's model package registry
    if not hasattr(spacy, '_model_packages'):
        spacy._model_packages = {}
    spacy._model_packages["en_core_web_sm"] = str(spacy_model_dir)
```

Also verify the pipeline creation doesn't defer model loading.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_kokoro_synthesis_frozen.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tts.py
git commit -m "fix: ensure spaCy model registered for Kokoro synthesis in frozen builds"
```

---

### Task 5: Build and Test Executable End-to-End

**Files:**
- Modify: None (verification step)
- Run: `build/nuitka/build_exe.py`

**Interfaces:**
- Consumes: All previous fixes
- Produces: Working dist/AIMO/AIMO.exe with all TTS backends functional

- [ ] **Step 1: Build the executable**

Run: `python build/nuitka/build_exe.py`
Expected: Build completes successfully, dist/AIMO/AIMO.exe created (~100MB)

- [ ] **Step 2: Test Kokoro TTS in executable**

Run: `dist/AIMO/AIMO.exe --test-tts kokoro "Hello world"`
Expected: Audio file generated, no errors

- [ ] **Step 3: Test Piper TTS in executable**

Run: `dist/AIMO/AIMO.exe --test-tts piper "Hello world"`
Expected: Audio file generated, no phontab errors

- [ ] **Step 4: Test Breeze TTS in executable**

Run: `dist/AIMO/AIMO.exe --test-tts breeze "Hello world"`
Expected: Audio file generated (if models available)

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "test: verify all TTS backends work in built executable"
```

---

### Task 6: Add Missing Test Infrastructure

**Files:**
- Create: `tests/test_spacy_data_early.py`
- Create: `tests/test_kokoro_pipeline_frozen.py`
- Create: `tests/test_espeak_data_bundled.py`
- Create: `tests/test_kokoro_synthesis_frozen.py`

**Interfaces:**
- Consumes: pytest, test doubles for frozen environment
- Produces: Regression tests for all fixes

- [ ] **Step 1: Create test file for SPACY_DATA early setup**

```python
# tests/test_spacy_data_early.py
import sys
import os
from pathlib import Path

def test_spacy_data_set_early(monkeypatch, tmp_path):
    """Test that SPACY_DATA is set at module import in frozen mode."""
    # Setup fake frozen environment
    monkeypatch.setattr(sys, "frozen", True)
    fake_internal = tmp_path / "_internal"
    fake_internal.mkdir()
    monkeypatch.setattr(sys, "executable", str(tmp_path / "fake.exe"))
    
    # Re-import tts module to trigger early setup
    import importlib
    import tts
    importlib.reload(tts)
    
    assert os.environ.get("SPACY_DATA") == str(fake_internal)
```

- [ ] **Step 2: Create test file for Kokoro pipeline in frozen mode**

```python
# tests/test_kokoro_pipeline_frozen.py
import sys
from unittest.mock import patch, MagicMock

def test_get_kokoro_pipeline_frozen():
    """Test _get_kokoro_pipeline works with bundled spaCy model."""
    # Mock frozen environment and spaCy model
    with patch.object(sys, "frozen", True):
        with patch("tts.APP_DIR", Path("/fake/app")):
            # Mock spaCy model directory exists
            with patch("pathlib.Path.exists", return_value=True):
                with patch("spacy.load") as mock_load:
                    mock_nlp = MagicMock()
                    mock_load.return_value = mock_nlp
                    
                    from tts import _get_kokoro_pipeline
                    pipeline = _get_kokoro_pipeline("en")
                    
                    assert pipeline is not None
                    mock_load.assert_called()
```

- [ ] **Step 3: Create test file for espeak-ng data bundled**

```python
# tests/test_espeak_data_bundled.py
import sys
from unittest.mock import patch

def test_espeak_data_in_spec():
    """Test that AIMO.spec includes espeak-ng data collection."""
    spec_path = Path("AIMO.spec")
    content = spec_path.read_text()
    
    assert "collect_all('espeak')" in content
    assert "collect_all('espeakng_loader')" in content
    assert "collect_all('phonemizer')" in content
```

- [ ] **Step 4: Create test file for Kokoro synthesis**

```python
# tests/test_kokoro_synthesis_frozen.py
import sys
from unittest.mock import patch, MagicMock

def test_kokoro_synthesis_frozen():
    """Test Kokoro synthesis works in frozen mode."""
    with patch.object(sys, "frozen", True):
        with patch("tts._get_kokoro_pipeline") as mock_pipeline:
            # Mock pipeline that returns audio
            mock_result = MagicMock()
            mock_result.audio = [0.0] * 16000  # 1 second of silence
            mock_pipeline.return_value = iter([mock_result])
            
            from tts import synthesize, TTS_BACKEND
            TTS_BACKEND = "kokoro"
            
            result = synthesize("Test", language="en")
            assert result["audio_path"] is not None
            assert result["duration_ms"] > 0
```

- [ ] **Step 5: Run all tests and commit**

Run: `pytest tests/test_*_frozen.py -v`
Expected: All PASS

```bash
git add tests/
git commit -m "test: add regression tests for frozen TTS backend fixes"
```

---

## Plan Summary

This plan addresses the 4 remaining issues in the AIMO executable:

1. **SPACY_DATA timing** - Set at module import (Task 1) so it's ready before any spaCy usage
2. **spaCy model loading** - Robust loading with explicit registration (Task 2)
3. **espeak-ng data** - Added to PyInstaller spec for Piper (Task 3)
4. **Kokoro synthesis crash** - Ensure model registered for name-based lookup (Task 4)
5. **End-to-end verification** - Build and test all backends (Task 5)
6. **Regression tests** - Prevent future regressions (Task 6)

Total: 6 tasks, each independently testable and commit-able.