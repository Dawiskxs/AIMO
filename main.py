"""
main.py
-------
Application entry point.

When run as a packaged (PyInstaller/Nuitka) binary, ``sys.executable`` is this app
rather than a Python interpreter, so the binary doubles as the launcher for the
bundled device emulator: ``AIMO --run-device-emulator --serial <port>`` is how
routes.py starts the emulator subprocess in a frozen build.
"""

import argparse
import logging
import sys
import threading
import traceback
from pathlib import Path

# Frozen executable detection (works with Nuitka and PyInstaller)
IS_FROZEN = getattr(sys, "frozen", False)
APP_DIR = Path(sys.executable).parent if IS_FROZEN else Path(__file__).parent


def get_app_dir() -> Path:
    """Get application directory (works in frozen exe and normal)."""
    return APP_DIR


def _parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="AIMO - AI Motion Controller")
    parser.add_argument("--version", action="store_true", help="Show version and exit")
    parser.add_argument("--test", action="store_true", help="Run self-tests and exit")
    parser.add_argument("--run-device-emulator", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-webview", action="store_true", help="Run without native webview (use external browser)")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode: keep console visible, show logs, don't hide on error")
    parser.add_argument("--debug-dual", action="store_true", help="Debug dual-window mode: console + webview both visible")
    return parser.parse_args()


def _run_device_emulator() -> None:
    """Hand off to the bundled device emulator (frozen-build subcommand)."""
    sys.argv.remove("--run-device-emulator")
    import device_emulator
    device_emulator.main()


def _run_flask_app(app, host: str, port: int, debug: bool):
    """Run Flask app in a separate thread with error handling."""
    try:
        app.run(
            host=host,
            port=port,
            debug=debug,
            threaded=True,
            use_reloader=False,
        )
    except Exception as e:
        logging.getLogger(__name__).error("Flask thread crashed: %s", e)
        traceback.print_exc()
        # Keep console open in debug mode
        if getattr(sys, 'frozen', False) and (getattr(sys, '_debug_mode', False) or getattr(sys, '_debug_dual', False)):
            input("\nFlask crashed. Press Enter to exit...")


def _create_webview_window(url: str, debug_mode: bool = False):
    """Create and run native webview window."""
    import webview
    
    # Create native window with embedded browser
    window = webview.create_window(
        title="AIMO",
        url=url,
        width=1200,
        height=800,
        min_size=(800, 600),
        text_select=True,
        zoomable=True,
    )
    
    # Add error handler for webview
    def on_loaded():
        logging.getLogger(__name__).info("WebView loaded successfully")
    
    def on_error(error):
        logging.getLogger(__name__).error("WebView error: %s", error)
    
    window.events.loaded += on_loaded
    # webview doesn't have direct error event, but we can catch exceptions
    
    # Start webview event loop (blocks until window closed)
    webview.start(debug=debug_mode)


def _run_debug_dual_mode(url: str):
    """Run debug dual-window mode: console + webview both visible."""
    import webview
    
    # Don't hide console - keep it visible for logs
    # Create webview window
    window = webview.create_window(
        title="AIMO",
        url=url,
        width=1200,
        height=800,
        min_size=(800, 600),
        text_select=True,
        zoomable=True,
    )
    
    print(f"\n{'='*60}")
    print("AIMO Debug Dual-Window Mode")
    print(f"{'='*60}")
    print(f"WebView URL: {url}")
    print(f"Console: This window shows all logs")
    print(f"WebView: Separate window with embedded browser")
    print(f"Close WebView window to exit")
    print(f"{'='*60}\n")
    
    # Start webview with debug enabled for console output
    webview.start(debug=True)


def main() -> None:
    args = _parse_args()
    
    # Store debug flags globally for Flask thread
    sys._debug_mode = args.debug
    sys._debug_dual = args.debug_dual

    if args.version:
        print("AIMO 1.0.0")
        return
    
    if args.test:
        # Run self-tests
        import subprocess
        # In frozen builds, use the bundled python.exe instead of sys.executable (which is AIMO.exe)
        if getattr(sys, "frozen", False):
            python_exe = Path(sys.executable).parent / "_internal" / "python.exe"
            if python_exe.exists():
                python_cmd = str(python_exe)
            else:
                python_cmd = sys.executable
        else:
            python_cmd = sys.executable
        sys.exit(subprocess.run([python_cmd, "-m", "pytest", "tests/", "-x"]).returncode)
    
    if args.run_device_emulator:
        _run_device_emulator()
        return

    from app_factory import create_app
    from config import FLASK_DEBUG, FLASK_HOST, FLASK_PORT

    app = create_app()
    logging.getLogger(__name__).info(
        "Starting OSSM Controller on %s:%d", FLASK_HOST, FLASK_PORT
    )

    # Determine URL
    visit_host = "127.0.0.1" if FLASK_HOST in ("0.0.0.0", "::") else FLASK_HOST
    url = f"http://{visit_host}:{FLASK_PORT}"

    # Start Flask in background thread
    debug = FLASK_DEBUG and not getattr(sys, "frozen", False)
    flask_thread = threading.Thread(
        target=_run_flask_app,
        args=(app, FLASK_HOST, FLASK_PORT, debug),
        daemon=True,
    )
    flask_thread.start()

    # Wait a moment for Flask to start
    import time
    time.sleep(1.5)

    # Determine mode
    use_webview = IS_FROZEN and not args.no_webview
    
    if args.debug_dual:
        # Debug dual-window mode: console + webview both visible
        logging.getLogger(__name__).info("Starting DEBUG DUAL-WINDOW mode...")
        _run_debug_dual_mode(url)
    elif use_webview:
        # Native webview mode (default for frozen builds)
        logging.getLogger(__name__).info("Starting native webview window...")
        _create_webview_window(url, debug_mode=args.debug)
    else:
        # Fallback: open in external browser
        import webbrowser
        webbrowser.open(url)
        logging.getLogger(__name__).info("Opened in external browser. Press Ctrl+C to stop.")
        try:
            flask_thread.join()
        except KeyboardInterrupt:
            logging.getLogger(__name__).info("Shutting down...")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logging.getLogger(__name__).critical("Fatal error: %s", e)
        traceback.print_exc()
        # Keep console open in debug mode or frozen mode
        if getattr(sys, 'frozen', False) and (getattr(sys, '_debug_mode', False) or getattr(sys, '_debug_dual', False)):
            input("\nFatal error. Press Enter to exit...")
        sys.exit(1)
