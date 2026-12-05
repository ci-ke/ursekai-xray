#!/usr/bin/env python3

from __future__ import annotations

import socket
import subprocess
import time
import webbrowser
import signal
import sys
import os

DEFAULT_PORT = 8000
MAX_PORT_TRIES = 20  # try 8000, 8001, ... up to DEFAULT_PORT + MAX_PORT_TRIES - 1


def is_port_available(port: int) -> bool:
    """Check whether we can bind to the given TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("0.0.0.0", port))
        except OSError:
            return False
    return True


def is_port_open(port: int, timeout: float = 0.5) -> bool:
    """Check whether something is accepting connections on the port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_until_ready(
    server: subprocess.Popen[bytes], port: int, timeout: float = 5.0
) -> bool:
    """Wait until the server is accepting connections or exits."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if server.poll() is not None:
            return False
        if is_port_open(port):
            return True
        time.sleep(0.1)
    return False


def terminate_server(server: subprocess.Popen[bytes]) -> None:
    server.terminate()
    try:
        server.wait(timeout=3)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()


def launch_server(
    start_port: int, max_tries: int
) -> tuple[subprocess.Popen[bytes], int] | None:
    """Start http.server on the first usable port. Returns (process, port)."""
    for port in range(start_port, start_port + max_tries):
        if not is_port_available(port):
            print(f"Port {port} is already in use, trying next port...")
            continue

        print(f"Starting server on port {port}...")
        server = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        if wait_until_ready(server, port):
            return server, port

        print(f"Port {port} could not be used, trying next port...")
        if server.poll() is None:
            terminate_server(server)

    return None


def main() -> None:
    print("Starting MySekai X-Ray...")
    print()

    result = launch_server(DEFAULT_PORT, MAX_PORT_TRIES)
    if result is None:
        print(
            f"Error: no available port found in range "
            f"{DEFAULT_PORT}-{DEFAULT_PORT + MAX_PORT_TRIES - 1}"
        )
        sys.exit(1)

    server, port = result
    url = f"http://localhost:{port}/paint_local.html"

    print()
    print(f"Running on http://localhost:{port}")
    print("Your browser will be opened automatically")
    print()

    try:
        print(f"Opening browser at {url}...")
        webbrowser.open(url)

        print()
        print("Server is running. Press Ctrl+C to stop...")
        print()

        server.wait()

    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        terminate_server(server)
        print(f"Server stopped. Port {port} released.")
    except Exception as e:
        print(f"Error: {e}")
        if server.poll() is None:
            server.kill()
    finally:
        sys.exit(0)

if __name__ == "__main__":
    main()
