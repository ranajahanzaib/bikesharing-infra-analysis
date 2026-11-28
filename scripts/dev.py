#!/usr/bin/env python3
"""Run and supervise the Go API and Next.js development server."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
children: list[subprocess.Popen[bytes]] = []
stopping = False


def request_stop(_signum: int, _frame: object) -> None:
    global stopping
    stopping = True


def stop_processes() -> None:
    for child in children:
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    deadline = time.monotonic() + 8
    for child in children:
        remaining = max(0, deadline - time.monotonic())
        try:
            child.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def main() -> int:
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    environment = os.environ.copy()
    environment.setdefault("CGO_ENABLED", "0")
    api = subprocess.Popen(
        ["go", "run", "./services/api"], cwd=ROOT, env=environment, start_new_session=True
    )
    children.append(api)
    web = subprocess.Popen(
        ["pnpm", "--filter", "@veloatlas/web", "dev"],
        cwd=ROOT,
        env=environment,
        start_new_session=True,
    )
    children.append(web)
    print("VeloAtlas API: http://127.0.0.1:8080", flush=True)
    print("VeloAtlas web: http://127.0.0.1:3000", flush=True)

    try:
        while not stopping:
            for child in children:
                code = child.poll()
                if code is not None:
                    return code
            time.sleep(0.2)
    finally:
        stop_processes()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
