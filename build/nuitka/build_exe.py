#!/usr/bin/env python3
"""PyInstaller build script for AIMO standalone executable (Windows)."""
import argparse
import subprocess
import sys
import shutil
from pathlib import Path

# Import spacy for model path
try:
    import spacy
    import spacy.util
except ImportError:
    spacy = None
    spacy_util = None


def main():
    parser = argparse.ArgumentParser(description="Build AIMO executable")
    parser.add_argument("--debug", action="store_true", help="Build with console visible (debug mode)")
    parser.add_argument("--debug-dual", action="store_true", help="Build with console + webview both visible (dual debug)")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent.parent

    # PyInstaller command - use the .spec file which has all the collect_all() calls for local modules
    spec_file = project_root / "AIMO.spec"
    if not spec_file.exists():
        print(f"ERROR: Spec file not found at {spec_file}")
        return 1
    
    # Console visibility (handled by .spec file, but we can override with --console/--windowed if needed)
    # Note: these options are not valid when using a .spec file, so we don't pass them
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",                      # Clean output directory before building
        str(spec_file)
    ]

    print(f"Building with PyInstaller ({'DEBUG' if args.debug or args.debug_dual else 'RELEASE'} mode)...")
    result = subprocess.run(cmd, cwd=project_root)
    if result.returncode != 0:
        return result.returncode

    # Bundle SoX binaries
    print("Bundling SoX binaries...")
    sox_result = subprocess.run([
        sys.executable, "build/nuitka/bundle_sox.py"
    ], cwd=project_root)
    if sox_result.returncode != 0:
        print("Warning: SoX bundling had issues (non-fatal)")

    # Post-process: bundle everything into dist/AIMO
    import shutil
    dist_dir = project_root / "dist"
    aimo_dir = dist_dir / "AIMO"

    # Check where PyInstaller actually put the output
    # With --name AIMO and --onedir, PyInstaller creates dist/AIMO/ by default
    if not aimo_dir.exists():
        print(f"ERROR: PyInstaller output not found at {aimo_dir}")
        # Try alternative location (dist_nuitka/main.dist)
        alt_dir = project_root / "dist_nuitka" / "main.dist"
        if alt_dir.exists():
            print(f"Found output at alternative location {alt_dir}, copying to {aimo_dir}")
            if aimo_dir.exists():
                shutil.rmtree(aimo_dir)
            shutil.copytree(alt_dir, aimo_dir)
        else:
            print(f"ERROR: PyInstaller output not found at {aimo_dir} or {alt_dir}")
            return 1

    print(f"Found PyInstaller output at {aimo_dir}")

    # Bundle SoX into the AIMO directory
    sox_src = project_root / "dist_nuitka" / "main.dist" / "sox"
    if not sox_src.exists():
        sox_src = project_root / "dist" / "sox"  # fallback

    sox_dst = aimo_dir / "sox"
    if sox_src.exists():
        if sox_dst.exists():
            shutil.rmtree(sox_dst)
        shutil.copytree(sox_src, sox_dst)
        print(f"Copied SoX to {aimo_dir}/sox/")

    # Copy Piper models if they exist
    piper_src = project_root / "data" / "models" / "piper"
    piper_dst = aimo_dir / "data" / "models" / "piper"
    piper_dst.parent.mkdir(parents=True, exist_ok=True)
    if piper_src.exists():
        if piper_dst.exists():
            shutil.rmtree(piper_dst)
        shutil.copytree(piper_src, piper_dst)
        print(f"Copied Piper models to {aimo_dir}/data/models/piper/")

    # Copy Breeze models if they exist
    breeze_src = project_root / "data" / "models" / "breeze"
    breeze_dst = aimo_dir / "data" / "models" / "breeze"
    if breeze_src.exists():
        if breeze_dst.exists():
            shutil.rmtree(breeze_dst)
        shutil.copytree(breeze_src, breeze_dst)
        print(f"Copied Breeze models to {aimo_dir}/data/models/breeze/")

    # Copy spaCy model (required by Kokoro TTS)
    if spacy:
        # Try different ways to find the spaCy model package
        spacy_pkg_path = None
        try:
            # Try using spacy's model path (this gives the package directory)
            spacy_pkg_path = Path(spacy.util.get_module_path("en_core_web_sm"))
        except (AttributeError, ValueError):
            pass
        if not spacy_pkg_path:
            # Fallback: check common locations for the PACKAGE directory
            for base in [Path(spacy.__file__).parent / "en_core_web_sm", Path(spacy.__file__).parent.parent / "en_core_web_sm"]:
                if base.exists() and (base / "__init__.py").exists():
                    spacy_pkg_path = base
                    break
        if spacy_pkg_path and spacy_pkg_path.exists():
            # Copy the ENTIRE package directory (including en_core_web_sm-3.8.0 data dir)
            spacy_dst = aimo_dir / "_internal" / "en_core_web_sm"
            if spacy_dst.exists():
                shutil.rmtree(spacy_dst)
            shutil.copytree(spacy_pkg_path, spacy_dst)
            print(f"Copied spaCy en_core_web_sm package to {aimo_dir}/_internal/en_core_web_sm/")
        else:
            print(f"Warning: spaCy en_core_web_sm package not found at {spacy_pkg_path}")
    else:
        print("Warning: spaCy not installed, skipping model copy")

    # Fix: PyInstaller creates python.exe as a directory with the executable inside
    # Ensure python.exe exists in _internal as a FILE (not a directory)
    # But on Python 3.14 PyInstaller creates a directory called "python.exe" with the executable inside
    target_exe = aimo_dir / "_internal" / "python.exe"
    if target_exe.is_dir():
        # PyInstaller created a directory named "python.exe" with the executable inside
        # Find the executable inside the directory (could be python.exe or python3.exe)
        nested_exe = None
        for name in ["python.exe", "python3.exe", "python3.14.exe"]:
            candidate = target_exe / name
            if candidate.exists():
                nested_exe = candidate
                break
        if nested_exe:
            # Copy the executable to a temp location, then remove the directory and move it back
            temp_exe = aimo_dir / "_internal" / "python_temp.exe"
            shutil.copy2(nested_exe, temp_exe)
            shutil.rmtree(target_exe)
            shutil.move(temp_exe, target_exe)
            print(f"Fixed python.exe: moved from nested directory ({nested_exe.name}) to _internal/python.exe")
        else:
            # List what's inside for debugging
            contents = list(target_exe.iterdir())
            print(f"Warning: Found python.exe directory but no executable inside. Contents: {[c.name for c in contents]}")
            # Fallback: copy from system Python
            system_python = Path(sys.executable)
            if system_python.exists():
                shutil.rmtree(target_exe)
                shutil.copy2(system_python, target_exe)
                print(f"Copied python.exe from system Python to _internal/python.exe")
    elif not target_exe.exists():
        # Check if python.exe exists at the bundle root (where PyInstaller puts it by default)
        root_exe = aimo_dir / "python.exe"
        if root_exe.exists():
            shutil.copy2(root_exe, target_exe)
            root_exe.unlink()  # remove from root since we want it in _internal
            print(f"Moved python.exe from root to _internal/python.exe")
        else:
            # Fallback: copy from system Python
            system_python = Path(sys.executable)
            if system_python.exists():
                shutil.copy2(system_python, target_exe)
                print(f"Copied python.exe from system Python to _internal/python.exe")
            else:
                print(f"Warning: Could not find system python.exe at {system_python}")
    else:
        print(f"python.exe already exists at {target_exe}")

    # Also ensure python3.dll and python314.dll exist in _internal
    for dll in ["python3.dll", "python314.dll"]:
        dll_src = Path(sys.base_prefix) / dll
        dll_dst = aimo_dir / "_internal" / dll
        if dll_src.exists() and not dll_dst.exists():
            shutil.copy2(dll_src, dll_dst)
            print(f"Copied {dll} to _internal/")

    print(f"Build complete: {aimo_dir}/ (with python.exe)")
    if args.debug or args.debug_dual:
        print("DEBUG MODE: Console will be visible!")
    return 0


if __name__ == "__main__":
    sys.exit(main())