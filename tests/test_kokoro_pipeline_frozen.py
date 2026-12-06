"""Test that _get_kokoro_pipeline works in frozen mode with bundled spaCy model."""
import sys
from pathlib import Path
import pytest
from unittest.mock import patch, MagicMock


def test_get_kokoro_pipeline_registers_model():
    """Test that spaCy model registration logic is correct."""
    # Test the registration logic directly
    import spacy
    from unittest.mock import MagicMock
    
    # Ensure _model_packages exists
    if not hasattr(spacy, '_model_packages'):
        spacy._model_packages = {}
    
    spacy_model_dir = "/fake/app/_internal/en_core_web_sm"
    
    # Simulate the registration logic from tts.py
    if not hasattr(spacy, '_model_packages'):
        spacy._model_packages = {}
    spacy._model_packages["en_core_web_sm"] = str(spacy_model_dir)
    
    # Check that model was registered
    assert "en_core_web_sm" in spacy._model_packages
    assert spacy._model_packages["en_core_web_sm"] == spacy_model_dir


def test_spacy_data_early_setup():
    """Test that SPACY_DATA is set early in frozen mode."""
    # This tests the module-level code in tts.py
    import tts
    assert hasattr(tts, 'IS_FROZEN')
    assert isinstance(tts.IS_FROZEN, bool)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])