"""Entry point for the Student Attendance & Shortage Alert system.

Usage:
    python main.py --cli    -> interactive terminal CLI menu (also default)
    python main.py --web    -> launch the Flask localhost web dashboard
"""

from __future__ import annotations

import argparse
import socket
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def find_free_port(start: int = 5000, end: int = 5019,
                   host: str = "127.0.0.1") -> int:
    """Return the first unbound TCP port in [start, end] on *host*."""
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port found on {host} in {start}-{end}.")


def _create_register():
    from core.register import AttendanceRegister
    from core.seed import seed_if_missing

    seed_if_missing()
    return AttendanceRegister()


def launch_web(register=None, port: int | None = None) -> int:
    """Start the Flask server in a daemon thread, open the browser, and block until Ctrl+C."""
    if register is None:
        register = _create_register()

    from web.app import create_app

    if port is None:
        port = find_free_port()
    app = create_app(register)
    url = f"http://127.0.0.1:{port}"

    # use_reloader=False keeps Werkzeug safe inside a daemon thread.
    server = threading.Thread(
        target=lambda: app.run(
            host="127.0.0.1",
            port=port,
            debug=False,
            use_reloader=False,
            threaded=True,
        ),
        daemon=True,
    )
    server.start()
    print(f"Localhost web dashboard: {url}")
    print("Press Ctrl+C in this window to stop the server.")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        while True:
            server.join(0.5)
    except KeyboardInterrupt:
        print("\nServer stopped.")
    return port


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Student Attendance & Shortage Alert"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--cli",
        action="store_true",
        help="run the interactive terminal CLI menu (default)",
    )
    mode.add_argument(
        "--web",
        action="store_true",
        help="launch the Flask web dashboard directly",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="fixed port for --web (default: scan 5000-5019)",
    )
    args = parser.parse_args(argv)

    if args.web:
        launch_web(port=args.port)
        return 0

    from cli import CLI

    try:
        CLI().run()
    except KeyboardInterrupt:
        print("\n\nInterrupted. Exiting cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
