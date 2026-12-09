"""Check the system tools the upload pipeline calls, when the server starts.

They are installed from sys_tools.lock when the image is built. The check runs
the conversions scripts/media_convert.sh performs on uploads, on tiny inputs
it makes itself: magick resize to WebP, an ffmpeg H.264 encode, the
libwebp_anim encoder, and pdftoppm. A tool that is missing or broken stops the
server before it serves /health, so the deploy fails on its health check
instead of an upload failing later.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


def _run(*cmd: str, cwd: Path) -> str:
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f"{cmd[0]}: {e}") from e
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} exited {done.returncode}: {done.stderr.strip()[:200]}")
    return done.stdout


def _magick(tmp: Path) -> None:
    _ = _run("magick", "-size", "100x100", "xc:red", "sample.png", cwd=tmp)
    _ = _run("magick", "sample.png", "-resize", "100x100", "-quality", "90", "sample.webp", cwd=tmp)
    if not (tmp / "sample.webp").stat().st_size:
        raise RuntimeError("magick wrote an empty WebP")


def _ffmpeg(tmp: Path) -> None:
    _ = _run(
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-f", "lavfi", "-i", "color=c=blue:s=320x240:d=1", "-c:v", "libx264", "sample.mp4",
        cwd=tmp,
    )
    if not (tmp / "sample.mp4").stat().st_size:
        raise RuntimeError("ffmpeg wrote an empty H.264 file")
    if "libwebp_anim" not in _run("ffmpeg", "-hide_banner", "-encoders", cwd=tmp):
        raise RuntimeError("ffmpeg has no libwebp_anim encoder")


def _pdftoppm(tmp: Path) -> None:
    _ = _run("pdftoppm", "-v", cwd=tmp)


CHECKS = {"magick": _magick, "ffmpeg": _ffmpeg, "pdftoppm": _pdftoppm}


def check_sys_tools() -> None:
    """Raise RuntimeError naming every tool that is missing or broken."""
    failed: list[str] = []
    with tempfile.TemporaryDirectory(prefix="sys_tools_") as d:
        for name, check in CHECKS.items():
            try:
                check(Path(d))
            except (RuntimeError, OSError) as e:
                failed.append(f"{name}: {e}")
    if failed:
        raise RuntimeError("system tools missing or broken (see sys_tools.lock):\n  " + "\n  ".join(failed))
