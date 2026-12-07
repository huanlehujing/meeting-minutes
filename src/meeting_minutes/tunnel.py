from __future__ import annotations

import re
import subprocess
import threading

from meeting_minutes import config

_URL_PATTERN = re.compile(r"https://[-\w.]+\.trycloudflare\.com")


def start_quick_tunnel(port: int) -> tuple[subprocess.Popen, str]:
    """启动 cloudflared 快速隧道，返回进程与公网网址。"""
    binary = config.load_config()["tunnel"]["binary"]
    proc = subprocess.Popen(
        [
            binary,
            "tunnel",
            "--no-autoupdate",
            "--protocol",
            "http2",
            "--edge-ip-version",
            "4",
            "--url",
            f"http://localhost:{port}",
        ],
        stderr=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        text=True,
    )
    holder: dict[str, str | None] = {"url": None}
    ready = threading.Event()

    def reader() -> None:
        for line in proc.stderr:  # type: ignore[union-attr]
            match = _URL_PATTERN.search(line)
            if match and holder["url"] is None:
                holder["url"] = match.group(0)
                ready.set()

    threading.Thread(target=reader, daemon=True).start()
    if not ready.wait(timeout=60):
        proc.terminate()
        raise RuntimeError("cloudflared 在 60 秒内未返回隧道网址")
    return proc, holder["url"]  # type: ignore[return-value]
