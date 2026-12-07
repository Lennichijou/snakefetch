"""Config defaults, TOML loading and validation."""
import os
import tomllib
from pathlib import Path

from .color import PALETTE

ALL_MODULES = [
    "os", "kernel", "shell", "python", "uptime", "mainboard",
    "cpu", "gpu", "ram", "disks", "locale", "battery",
]

DEFAULTS = {
    "accent": "magenta",
    "bold": True,
    "separator": ": ",
    "modules": list(ALL_MODULES),
    "hide_disks": [],
    "show_swatch": True,
}


def config_path(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    override = os.environ.get("SNAKEFETCH_CONFIG")
    if override:
        return Path(override)
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", "~")).expanduser() / "snakefetch" / "config.toml"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "snakefetch" / "config.toml"


def _copy_bool(raw: dict, cfg: dict, key: str) -> None:
    if isinstance(raw.get(key), bool):
        cfg[key] = raw[key]


def _copy_separator(raw: dict, cfg: dict) -> None:
    separator = raw.get("separator")
    if isinstance(separator, str):
        cfg["separator"] = separator


def _copy_accent(raw: dict, cfg: dict, warnings: list[str]) -> None:
    accent = raw.get("accent")
    if accent is None:
        return
    if isinstance(accent, str) and accent.lower() in PALETTE:
        cfg["accent"] = accent.lower()
        return
    warnings.append(f"unknown color '{accent}', expected one of: {', '.join(PALETTE)}")


def _copy_modules(raw: dict, cfg: dict, warnings: list[str]) -> None:
    modules = raw.get("modules")
    if not isinstance(modules, list):
        return
    unknown = [m for m in modules if not (isinstance(m, str) and m in ALL_MODULES)]
    if unknown:
        warnings.append(f"unknown modules ignored: {', '.join(map(str, unknown))}; "
                        f"valid: {', '.join(ALL_MODULES)}")
    chosen = {m for m in modules if m in ALL_MODULES}
    cfg["modules"] = [m for m in ALL_MODULES if m in chosen]


def _copy_hide_disks(raw: dict, cfg: dict) -> None:
    hide_disks = raw.get("hide_disks")
    if not isinstance(hide_disks, list):
        return
    items = [str(item) for item in hide_disks]
    cfg["hide_disks"] = [item.upper() for item in items] if os.name == "nt" else items


def load(explicit: str | None) -> tuple[dict, list[str]]:
    """Return (config, warnings). Warnings are user-facing strings, not printed here."""
    cfg = dict(DEFAULTS)
    cfg["modules"] = list(DEFAULTS["modules"])
    cfg["hide_disks"] = []
    warnings: list[str] = []
    path = config_path(explicit)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if explicit or os.environ.get("SNAKEFETCH_CONFIG"):
            warnings.append(f"config not found: {path}")
        return cfg, warnings
    except tomllib.TOMLDecodeError as exc:
        warnings.append(f"bad config {path}: {exc}")
        return cfg, warnings

    _copy_accent(raw, cfg, warnings)
    _copy_bool(raw, cfg, "bold")
    _copy_separator(raw, cfg)
    _copy_bool(raw, cfg, "show_swatch")
    _copy_modules(raw, cfg, warnings)
    _copy_hide_disks(raw, cfg)
    return cfg, warnings
