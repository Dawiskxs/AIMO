"""Test that espeak-ng data files are collected in PyInstaller spec."""
import pytest
from pathlib import Path


def test_espeak_collected_in_spec():
    """Test that AIMO.spec includes espeak-ng data collection."""
    spec_path = Path("AIMO.spec")
    content = spec_path.read_text()
    
    assert "collect_all('espeak')" in content
    assert "collect_all('espeakng_loader')" in content
    assert "collect_all('phonemizer')" in content


def test_misaki_espeak_collected_in_spec():
    """Test that misaki.espeak is already collected."""
    spec_path = Path("AIMO.spec")
    content = spec_path.read_text()
    
    assert "misaki.espeak" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])