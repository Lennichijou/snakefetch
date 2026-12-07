"""Regression tests for the Windows provider."""
import threading

import pytest

windows = pytest.importorskip("snakefetch.platforms.windows", reason="Windows-only provider")
from snakefetch import core  # noqa: E402


@pytest.fixture(autouse=True)
def reset_cim_cache():
    windows._cim_cache = None
    yield
    windows._cim_cache = None


CIM_OUTPUT = "GPU::|::FakeGPU\nVENDOR::|::VendorY\nPRODUCT::|::BOARD-X\nnoise line\n"


def test_cim_parses_expected_keys(monkeypatch):
    monkeypatch.setattr(core, "run_command", lambda cmd: CIM_OUTPUT)
    assert windows._cim() == {"GPU": "FakeGPU", "VENDOR": "VendorY", "PRODUCT": "BOARD-X"}


def test_cim_runs_subprocess_once_under_threads(monkeypatch):
    """Regression: concurrent callers must not see a half-filled cache nor spawn parallel powershells."""
    calls = []
    started = threading.Event()

    def slow_run(cmd):
        calls.append(cmd)
        started.set()
        threading.Event().wait(0.1)  # hold the "subprocess" open
        return CIM_OUTPUT

    monkeypatch.setattr(core, "run_command", slow_run)
    results = {}

    def worker(i):
        results[i] = dict(windows._cim())  # snapshot: readers use the dict immediately

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    started.wait(2)  # ensure the first call is mid-flight before the rest pile in
    for t in threads:
        t.join(5)

    assert len(calls) == 1, f"powershell spawned {len(calls)} times"
    assert all(r == {"GPU": "FakeGPU", "VENDOR": "VendorY", "PRODUCT": "BOARD-X"}
               for r in results.values()), results


def test_cim_failure_caches_empty(monkeypatch):
    monkeypatch.setattr(core, "run_command", lambda cmd: None)
    assert windows._cim() == {}


def test_disk_stats_use_shared_formatter(monkeypatch):
    monkeypatch.setattr(windows, "_logical_drives", lambda: ["C:\\"])
    monkeypatch.setattr(windows._k32, "GetDriveTypeW", lambda root: 3)
    monkeypatch.setattr(windows, "_fs_type", lambda root: "NTFS")
    Usage = type("U", (), {"total": 4096, "used": 1024})
    monkeypatch.setattr(windows.shutil, "disk_usage", lambda root: Usage())
    assert windows.disk_info() == [("C:\\", "C:\\", "1.00 KiB / 4.00 KiB (25.0%) - NTFS")]
