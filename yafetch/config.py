"""Config defaults, TOML loading and validation."""
import os
import sys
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
    "modules": ALL_MODULES,
    "hide_disks": [],
    "show_swatch": True,
}


def config_path(explicit: str | None) -> Path | None:
    if explicit:
        return Path(explicit)
    override = os.environ.get("YAFETCH_CONFIG")
    if override:
        return Path(override)
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", "~")).expanduser() / "yafetch" / "config.toml"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "yafetch" / "config.toml"


def _copy_bool(raw: dict, cfg: dict, key: str) -> None:
    if isinstance(raw.get(key), bool):
        cfg[key] = raw[key]


def _copy_separator(raw: dict, cfg: dict) -> None:
    separator = raw.get("separator")
    if isinstance(separator, str):
        cfg["separator"] = separator


def _copy_accent(raw: dict, cfg: dict) -> None:
    accent = raw.get("accent")
    if accent is None:
        return
    if isinstance(accent, str) and accent.lower() in PALETTE:
        cfg["accent"] = accent.lower()
        return
    print(f"yafetch: unknown color '{accent}', expected one of: {', '.join(PALETTE)}",
          file=sys.stderr)


def _copy_modules(raw: dict, cfg: dict) -> None:
    modules = raw.get("modules")
    if not isinstance(modules, list):
        return
    valid = [m for m in modules if isinstance(m, str) and m in ALL_MODULES]
    unknown = [m for m in modules if m not in valid]
    if unknown:
        print(f"yafetch: unknown modules ignored: {', '.join(map(str, unknown))}; "
              f"valid: {', '.join(ALL_MODULES)}", file=sys.stderr)
    cfg["modules"] = [m for m in ALL_MODULES if m in set(valid)]


def _copy_hide_disks(raw: dict, cfg: dict) -> None:
    hide_disks = raw.get("hide_disks")
    if not isinstance(hide_disks, list):
        return
    items = [str(item) for item in hide_disks]
    cfg["hide_disks"] = [item.upper() for item in items] if os.name == "nt" else items


def load(explicit: str | None) -> dict:
    cfg = dict(DEFAULTS)
    cfg["modules"] = list(ALL_MODULES)
    cfg["hide_disks"] = []
    path = config_path(explicit)
    if path is None:
        return cfg
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if explicit or os.environ.get("YAFETCH_CONFIG"):
            print(f"yafetch: config not found: {path}", file=sys.stderr)
        return cfg
    except tomllib.TOMLDecodeError as exc:
        print(f"yafetch: bad config {path}: {exc}", file=sys.stderr)
        return cfg

    _copy_accent(raw, cfg)
    _copy_bool(raw, cfg, "bold")
    _copy_separator(raw, cfg)
    _copy_bool(raw, cfg, "show_swatch")
    _copy_modules(raw, cfg)
    _copy_hide_disks(raw, cfg)
    return cfg
