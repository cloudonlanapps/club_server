"""The startup check of the upload tools from sys_tools.lock (#159).

subprocess is faked: these tests check what the check concludes, not the tools.
"""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from club_server import sys_tools


def _fake(missing: str = "", failing: str = "", no_webp_anim: bool = False):
    def run(cmd: tuple[str, ...] | list[str], cwd: Path, **_: object) -> subprocess.CompletedProcess[str]:
        name = cmd[0]
        if name == missing:
            raise FileNotFoundError(f"No such file or directory: '{name}'")
        if name == failing:
            return subprocess.CompletedProcess(cmd, 1, "", "broken")
        out = ""
        if "-encoders" in cmd:
            out = "" if no_webp_anim else " V....D libwebp_anim  libwebp WebP image"
        # The conversions leave a non-empty file behind, as the real tools do.
        target = cmd[-1]
        if target.endswith((".png", ".webp", ".mp4")):
            _ = (Path(cwd) / target).write_bytes(b"x")
        return subprocess.CompletedProcess(cmd, 0, out, "")

    return run


def test_every_tool_working_passes() -> None:
    with patch("club_server.sys_tools.subprocess.run", side_effect=_fake()):
        sys_tools.check_sys_tools()


def test_a_missing_tool_is_named() -> None:
    with patch("club_server.sys_tools.subprocess.run", side_effect=_fake(missing="magick")):
        with pytest.raises(RuntimeError, match="magick: magick: No such file"):
            sys_tools.check_sys_tools()


def test_a_failing_tool_is_named() -> None:
    with patch("club_server.sys_tools.subprocess.run", side_effect=_fake(failing="pdftoppm")):
        with pytest.raises(RuntimeError, match="pdftoppm -v exited 1: broken"):
            sys_tools.check_sys_tools()


def test_ffmpeg_without_libwebp_anim_fails() -> None:
    with patch("club_server.sys_tools.subprocess.run", side_effect=_fake(no_webp_anim=True)):
        with pytest.raises(RuntimeError, match="no libwebp_anim encoder"):
            sys_tools.check_sys_tools()


def test_every_failure_is_listed_at_once() -> None:
    def run(cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError(f"No such file or directory: '{cmd[0]}'")

    with patch("club_server.sys_tools.subprocess.run", side_effect=run):
        with pytest.raises(RuntimeError) as e:
            sys_tools.check_sys_tools()
    assert [line.split(":")[0].strip() for line in str(e.value).splitlines()[1:]] == ["magick", "ffmpeg", "pdftoppm"]
