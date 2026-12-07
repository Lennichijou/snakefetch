"""Tests for TOML config loading and validation."""
import os

import pytest

from snakefetch import config


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("SNAKEFETCH_CONFIG", "APPDATA", "XDG_CONFIG_HOME", "NO_COLOR"):
        monkeypatch.delenv(var, raising=False)


def write_cfg(tmp_path, text):
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def load(tmp_path, text):
    return config.load(write_cfg(tmp_path, text))


def test_defaults_when_missing_file():
    cfg, warnings = config.load("Z:/definitely/missing.toml")
    assert cfg == {**config.DEFAULTS, "modules": list(config.ALL_MODULES), "hide_disks": []}
    assert any("not found" in w for w in warnings)


def test_missing_auto_file_is_silent(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "no-such-dir"))
    cfg, warnings = config.load(None)  # no SNAKEFETCH_CONFIG, default location absent
    assert cfg["accent"] == "magenta"
    assert warnings == []


def test_bad_toml_keeps_defaults(tmp_path):
    cfg, warnings = load(tmp_path, "this is not ][ valid toml")
    assert cfg["accent"] == "magenta"
    assert any("bad config" in w for w in warnings)


def test_valid_values_applied(tmp_path):
    cfg, warnings = load(tmp_path, 'accent = "BRIGHT_CYAN"\nbold = false\nseparator = " => "\nshow_swatch = false\n')
    assert warnings == []
    assert cfg["accent"] == "bright_cyan"
    assert cfg["bold"] is False
    assert cfg["separator"] == " => "
    assert cfg["show_swatch"] is False


def test_unknown_accent_warns_keeps_default(tmp_path):
    cfg, warnings = load(tmp_path, 'accent = "pink"')
    assert cfg["accent"] == "magenta"
    assert any("unknown color" in w for w in warnings)


def test_wrong_type_falls_back_quietly(tmp_path):
    cfg, warnings = load(tmp_path, 'bold = "yes"\nseparator = 42\nmodules = "cpu"\n')
    assert cfg["bold"] is True
    assert cfg["separator"] == ": "
    assert cfg["modules"] == list(config.ALL_MODULES)


def test_modules_subset_and_order(tmp_path):
    cfg, _ = load(tmp_path, 'modules = ["gpu", "os"]')
    assert cfg["modules"] == ["os", "gpu"]  # display order, not user order


def test_modules_unknown_warns(tmp_path):
    cfg, warnings = load(tmp_path, 'modules = ["cpu", "magic"]')
    assert cfg["modules"] == ["cpu"]
    assert any("magic" in w for w in warnings)


def test_modules_deduplicated(tmp_path):
    cfg, warnings = load(tmp_path, 'modules = ["cpu", "cpu"]')
    assert cfg["modules"] == ["cpu"]
    assert warnings == []


@pytest.mark.skipif(os.name != "nt", reason="Windows drive normalization")
def test_hide_disks_uppercased_on_windows(tmp_path):
    cfg, _ = load(tmp_path, 'hide_disks = ["d:", "e:\\\\"]')
    assert cfg["hide_disks"] == ["D:", "E:\\"]


def test_defaults_not_mutated_by_load(tmp_path):
    cfg, _ = load(tmp_path, 'modules = ["cpu"]\nhide_disks = ["z:"]\n')
    cfg["modules"].append("junk")
    cfg["hide_disks"].append("junk")
    assert "junk" not in config.DEFAULTS["modules"]
    assert "junk" not in config.DEFAULTS["hide_disks"]
    assert "junk" not in config.ALL_MODULES


def test_config_path_explicit_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("SNAKEFETCH_CONFIG", "ignored.toml")
    assert str(config.config_path(str(tmp_path / "real.toml"))).endswith("real.toml")


def test_config_path_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("SNAKEFETCH_CONFIG", str(tmp_path / "env.toml"))
    assert config.config_path(None) == tmp_path / "env.toml"
