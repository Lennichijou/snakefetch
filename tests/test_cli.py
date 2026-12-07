"""Tests for CLI rendering via an injected fake provider (the seam)."""
import pytest

from snakefetch import cli, config


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("SNAKEFETCH_CONFIG", "NO_COLOR"):
        monkeypatch.delenv(var, raising=False)


class FakeProvider:
    """Satisfies platforms.Provider; every collector is deterministic."""

    def os_info(self): return "TestOS 1.0"
    def kernel_version(self): return "9.9.9"
    def shell_info(self): return "testsh 1.0"
    def cpu_info(self): return "Fake CPU 8 cores"
    def ram_usage(self): return "8.00 GiB / 16.00 GiB (50.0%)"
    def uptime(self): return "1 h 0 min"
    def motherboard_name(self): return "BOARD-X"
    def motherboard_vendor(self): return "VendorY"
    def gpu_info(self): return "FakeGPU 9000"
    def disk_info(self): return [("C:", "C:\\", "1 / 2 - FS"), ("D:", "D:\\", "3 / 4 - FS")]
    def locale_info(self): return "xx-XX"
    def battery_info(self): return None


def run(capsys, argv=(), provider=None):
    code = cli.main(list(argv), provider=provider or FakeProvider())
    out = capsys.readouterr()
    return code, out.out, out.err


def make_cfg(tmp_path, text):
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_main_no_color_rows(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'separator = ": "\nshow_swatch = false\n')
    code, out, err = run(capsys, ["--no-color", "--config", cfg])
    assert code == 0 and err == ""
    assert "OS: TestOS 1.0" in out
    assert "CPU: Fake CPU 8 cores" in out
    assert "Disk (C:): 1 / 2 - FS" in out
    assert "\033" not in out  # no ANSI when --no-color


def test_battery_none_row_skipped(tmp_path, capsys):
    cfg = make_cfg(tmp_path, "show_swatch = false\n")
    _, out, _ = run(capsys, ["--no-color", "--config", cfg])
    assert "Battery" not in out


def test_module_subset_hides_other_rows(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'modules = ["os", "cpu"]\n')
    _, out, _ = run(capsys, ["--no-color", "--config", cfg])
    assert "OS: TestOS 1.0" in out
    assert "CPU: Fake CPU 8 cores" in out
    for hidden in ("Kernel", "GPU", "RAM", "Disk", "Locale", "Shell", "Uptime", "Mainboard"):
        assert hidden not in out, hidden


def test_hide_disks(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'modules = ["disks"]\nhide_disks = ["C:"]\n')
    _, out, _ = run(capsys, ["--no-color", "--config", cfg])
    assert "Disk (C:)" not in out
    assert "Disk (D:)" in out


def test_hide_disks_match_mount_or_device(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'modules = ["disks"]\nhide_disks = ["D:\\\\"]\n')
    _, out, _ = run(capsys, ["--no-color", "--config", cfg])
    assert "Disk (D:)" not in out


def test_colors_present_without_no_color(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'accent = "cyan"\nshow_swatch = false\n')
    _, out, _ = run(capsys, ["--config", cfg])
    assert "\033[36m" in out  # cyan label prefix
    assert "\033[1m" in out   # bold
    assert "\033[0m" in out   # reset


def test_no_color_env_var_respected(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    cfg = make_cfg(tmp_path, "show_swatch = false\n")
    _, out, _ = run(capsys, ["--config", cfg])
    assert "\033" not in out


def test_warnings_printed_to_stderr(tmp_path, capsys):
    cfg = make_cfg(tmp_path, 'accent = "pink"\n')
    _, out, err = run(capsys, ["--no-color", "--config", cfg])
    assert "snakefetch: unknown color 'pink'" in err


def test_unsupported_platform_returns_1(capsys, monkeypatch):
    monkeypatch.setattr(cli.core, "provider", None)
    code = cli.main([], provider=None)
    out = capsys.readouterr()
    assert code == 1
    assert "unsupported platform" in out.err


def test_provider_conforms_to_protocol():
    from snakefetch.platforms import Provider
    assert isinstance(FakeProvider(), Provider)
