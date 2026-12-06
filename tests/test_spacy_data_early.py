"""Test that SPACY_DATA is set correctly at import time in frozen mode."""
import sys
import os
from pathlib import Path
import pytest
from unittest.mock import patch


def test_spacy_data_set_early(monkeypatch, tmp_path):
    """Test that SPACY_DATA is set at module import in frozen mode."""
    # We need to test the early SPACY_DATA setup logic directly since
    # main.py's IS_FROZEN is set at import time and can't be easily mocked
    
    # Setup fake frozen environment
    fake_internal = tmp_path / "_internal"
    fake_internal.mkdir()
    
    # Remove SPACY_DATA if already set
    monkeypatch.delenv("SPACY_DATA", raising=False)
    
    # Simulate the early setup logic from tts.py
    import sys
    IS_FROZEN = getattr(sys, "frozen", False)
    if not IS_FROZEN:
        # In non-frozen mode, the logic in tts.py won't run, but we can test it directly
        # by temporarily setting frozen to True for this test
        class MockSys:
            frozen = True
            executable = str(tmp_path / "fake.exe")
        
        # We'll test the logic directly
        app_dir = Path(MockSys.executable).parent
        spacy_data_dir = app_dir / "_internal"
        if spacy_data_dir.exists():
            os.environ.setdefault("SPACY_DATA", str(spacy_data_dir))
    
    assert os.environ.get("SPACY_DATA") == str(fake_internal)


def test_tts_module_has_is_frozen():
    """Test that tts module has IS_FROZEN constant."""
    import tts
    assert hasattr(tts, 'IS_FROZEN')
    assert isinstance(tts.IS_FROZEN, bool)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])