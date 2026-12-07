"""Tests for shared formatting helpers in core.py."""
import sys

import pytest

from snakefetch import core


@pytest.mark.parametrize(("amount", "expected"), [
    (0, "0 B"),
    (512, "512.00 B"),
    (1024, "1.00 KiB"),
    (1536, "1.50 KiB"),
    (1024 ** 2, "1.00 MiB"),
    (1024 ** 3, "1.00 GiB"),
    (1024 ** 4, "1.00 TiB"),
    (1024 ** 5, "1.00 PiB"),
    (1024 ** 6, "1024.00 PiB"),  # clamps at the largest unit
])
def test_byte_convert(amount, expected):
    assert core.byte_convert(amount) == expected


@pytest.mark.parametrize(("seconds", "expected"), [
    (0, "0 min"),
    (59, "0 min"),
    (60, "1 min"),
    (3599, "59 min"),
    (3600, "1 h 0 min"),
    (3661, "1 h 1 min"),
    (86400, "1 d 0 h 0 min"),
    (90061, "1 d 1 h 1 min"),
    (-5, "0 min"),  # negative input clamps to zero
])
def test_format_uptime(seconds, expected):
    assert core.format_uptime(seconds) == expected


def test_format_usage():
    assert core.format_usage(1024, 4096) == "1.00 KiB / 4.00 KiB (25.0%)"


def test_format_usage_zero_total():
    assert core.format_usage(0, 0) == "0 B / 0 B (0.0%)"


def test_format_disk_stats_delegates_to_format_usage():
    out = core.format_disk_stats(1024 ** 3, 4 * 1024 ** 3, "NTFS")
    assert out == "1.00 GiB / 4.00 GiB (25.0%) - NTFS"


def test_run_command_missing_binary():
    assert core.run_command(["definitely-not-a-real-binary-xyz"]) is None


def test_run_command_nonzero_exit():
    assert core.run_command([sys.executable, "-c", "raise SystemExit(3)"]) is None


def test_read_file_missing(tmp_path):
    assert core.read_file(str(tmp_path / "nope.txt")) is None


def test_read_file_blank_is_none(tmp_path):
    path = tmp_path / "blank.txt"
    path.write_text("   \n", encoding="utf-8")
    assert core.read_file(str(path)) is None


def test_read_file_ok(tmp_path):
    path = tmp_path / "ok.txt"
    path.write_text(" hello \n", encoding="utf-8")
    assert core.read_file(str(path)) == "hello"
