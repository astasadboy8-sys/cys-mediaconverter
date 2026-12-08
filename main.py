"""
main.py — CYS MediaConverter Modern Web-Desktop Launcher
Entrypoint:
- Running without arguments opens the Modern Standalone Desktop Window (pywebview / WebView2).
- Fallback to Browser App Mode (Edge/Chrome) if WebView2 is unavailable.
- Running with --tkinter runs the legacy CustomTkinter GUI.
- Running with arguments or --cli runs the Command Line Interface.
"""

import os
import sys
import time
import socket
import tempfile
import threading
import subprocess
import webbrowser
from pathlib import Path

# Safe stdout/stderr for GUI/noconsole mode
if sys.stdout is None:
    try:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    except Exception:
        pass
if sys.stderr is None:
    try:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    except Exception:
        pass

def get_bundle_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parent

APP_TITLE = "CYS MediaConverter"
BASE_DIR = str(get_bundle_dir())
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def _free_port(preferred: int = 58925) -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", preferred))
        return preferred
    except OSError:
        temp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        temp.bind(("127.0.0.1", 0))
        port = temp.getsockname()[1]
        temp.close()
        return port
    finally:
        try:
            sock.close()
        except Exception:
            pass


def wait_for_server(port: int, max_retries: int = 50) -> bool:
    for _ in range(max_retries):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                return True
        except Exception:
            time.sleep(0.05)
    return False


def find_browser_executable() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def _setup_native_drop(window):
    """WebView2 hides real file paths from JavaScript. pywebview exposes them only to a
    Python-side drop listener, so we catch the drop here and hand the paths to the page."""
    try:
        import json
        from webview.dom import DOMEventHandler

        def on_drop(event):
            try:
                files = (event.get("dataTransfer") or {}).get("files") or []
                paths = [f.get("pywebviewFullPath") for f in files if f.get("pywebviewFullPath")]
                if paths:
                    window.evaluate_js(f"window.handleNativeDrop && window.handleNativeDrop({json.dumps(paths)})")
            except Exception:
                pass

        window.events.loaded.wait(15)
        window.dom.body.events.drop += DOMEventHandler(on_drop, True, False)
    except Exception:
        pass


def run_web_desktop():
    server = None
    try:
        from server import app
        from werkzeug.serving import make_server

        port = _free_port(58925)
        url = f"http://127.0.0.1:{port}"

        server = make_server("127.0.0.1", port, app, threaded=True)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()

        wait_for_server(port)

        # Primary: Launch via native pywebview (WebView2)
        launched_webview = False
        try:
            import webview
            icon_ico = os.path.join(BASE_DIR, "app_icon.ico")
            window = webview.create_window(
                APP_TITLE,
                url,
                width=1280,
                height=840,
                min_size=(980, 680),
                confirm_close=False
            )
            launched_webview = True
            is_dev = not getattr(sys, "frozen", False)
            webview.start(_setup_native_drop, window, debug=is_dev)
        except Exception:
            launched_webview = False

        if not launched_webview:
            # Fallback 1: Browser App Mode (Edge or Chrome without browser tabs/borders)
            browser_exe = find_browser_executable()
            profile_dir = os.path.join(tempfile.gettempdir(), "cys_mediaconverter_profile")
            os.makedirs(profile_dir, exist_ok=True)
            if browser_exe:
                cmd = [
                    browser_exe,
                    f"--app={url}",
                    "--window-size=1280,840",
                    f"--user-data-dir={profile_dir}",
                    "--disable-extensions",
                    "--disable-default-apps",
                    "--disable-features=Translate",
                    "--disable-translate"
                ]
                proc = subprocess.Popen(cmd)
                while proc.poll() is None:
                    time.sleep(0.5)
            else:
                webbrowser.open(url)
                while server_thread.is_alive():
                    time.sleep(1)

    except Exception as exc:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"Aplikasi gagal dijalankan:\n\n{exc}", APP_TITLE, 0x10)
    finally:
        if server is not None:
            try:
                server.shutdown()
            except Exception:
                pass


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("--help", "-h", "--cli"):
        import convert_cli
        convert_cli.main()
    elif len(sys.argv) > 1 and sys.argv[1] == "--tkinter":
        import gui
        gui.main()
    elif len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        import convert_cli
        convert_cli.main()
    else:
        run_web_desktop()


if __name__ == "__main__":
    main()
