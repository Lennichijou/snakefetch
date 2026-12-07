"""CLI entry point and rendering."""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, NamedTuple

from . import color, config
from . import core

Row = tuple[str, object]


class ModuleSpec(NamedTuple):
    """One module: the collector jobs it needs and how it turns results into rows."""
    jobs: dict[str, Callable[[], object]]
    rows: Callable[[dict, dict], list[Row]]


def _one_row(label: str, key: str, collect: Callable[[], object]) -> ModuleSpec:
    """Spec for a module shown as one "Label: value" row; skipped when value is None."""
    def rows(info: dict, _cfg: dict) -> list[Row]:
        value = info.get(key)
        return [] if value is None else [(label, value)]
    return ModuleSpec({key: collect}, rows)


def _mainboard_rows(info: dict, _cfg: dict) -> list[Row]:
    return [(label, info[key]) for key, label in (
        ("mb_vendor", "Mainboard Vendor"),
        ("mb_name", "Mainboard Model Name"),
    ) if info.get(key) is not None]


def _disk_rows(info: dict, cfg: dict) -> list[Row]:
    hidden = set(cfg["hide_disks"])
    rows: list[Row] = []
    for device, mount, stats in info.get("disks") or []:
        keys = {device, mount,
                os.path.splitdrive(mount)[0].upper(),
                os.path.splitdrive(device)[0].upper()}
        if keys & hidden:
            continue
        rows.append((f"Disk ({device})", stats))
    return rows


def _module_specs(provider) -> dict[str, ModuleSpec]:
    return {
        "os": _one_row("OS", "os_name", provider.os_info),
        "kernel": _one_row("Kernel", "kernel", provider.kernel_version),
        "shell": _one_row("Shell", "shell_info", provider.shell_info),
        "python": _one_row("Python Version", "py_version", core.python_version),
        "uptime": _one_row("Uptime", "uptime", provider.uptime),
        "mainboard": ModuleSpec(
            {"mb_name": provider.motherboard_name, "mb_vendor": provider.motherboard_vendor},
            _mainboard_rows,
        ),
        "gpu": _one_row("GPU", "gpu", provider.gpu_info),
        "cpu": _one_row("CPU", "cpu", provider.cpu_info),
        "ram": _one_row("RAM", "ram", provider.ram_usage),
        "disks": ModuleSpec({"disks": provider.disk_info}, _disk_rows),
        "locale": _one_row("Locale", "locale_info", provider.locale_info),
        "battery": _one_row("Battery", "battery", provider.battery_info),
    }


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure") and (sys.stdout.encoding or "").lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(errors="replace")


def _gather(specs: dict[str, ModuleSpec], wanted: list[str]) -> dict[str, object]:
    jobs: dict[str, Callable[[], object]] = {
        "username": core.username,
        "hostname": core.hostname,
    }
    for module in wanted:
        jobs.update(specs[module].jobs)
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as pool:
        futures = {key: pool.submit(fn) for key, fn in jobs.items()}
        return {key: future.result() for key, future in futures.items()}


def _collect_rows(info: dict, cfg: dict, specs: dict[str, ModuleSpec]) -> list[Row]:
    rows: list[Row] = []
    for module in cfg["modules"]:
        rows.extend(specs[module].rows(info, cfg))
    return rows


def _make_label(cfg: dict, no_color: bool) -> Callable[[str], str]:
    separator = cfg["separator"]
    if no_color:
        return lambda text: f"{text}{separator}"
    accent = color.resolve(cfg["accent"])
    bold = color.BOLD if cfg["bold"] else ""
    return lambda text: f"{accent}{bold}{text}{color.RESET}{separator}"


def _print_swatch() -> None:
    print("")
    for value in color.Colors:
        print(f"{value.value}███", end="")
    print()
    for value in color.IntenseColors:
        print(f"{value.value}███", end="")
    print()


def _render(info: dict, cfg: dict, no_color: bool, rows: list[Row]) -> None:
    label = _make_label(cfg, no_color)
    header = "" if no_color else color.resolve(cfg["accent"])
    header_bold = color.BOLD if header and cfg["bold"] else ""
    who = f"{info['username']}@{info['hostname']}"

    print("")
    print(f"{header}{header_bold}{who}")
    print("=" * len(who))
    for name, value in rows:
        print(f"{label(name)}{value}")

    if cfg["show_swatch"] and not no_color:
        _print_swatch()

    print("\n")


def main(argv=None, provider=None) -> int:
    parser = argparse.ArgumentParser(prog="snakefetch", description="yet another fetch app")
    parser.add_argument("--config", help="path to config.toml (default: auto)")
    parser.add_argument("--no-color", action="store_true",
                        help="disable ANSI colors (also respects the NO_COLOR env var)")
    args = parser.parse_args(argv)

    _configure_stdout()
    provider = provider if provider is not None else core.provider
    if provider is None:
        print(f"snakefetch: unsupported platform: {core.SYSTEM}", file=sys.stderr)
        return 1

    no_color = args.no_color or bool(os.environ.get("NO_COLOR"))
    cfg, warnings = config.load(args.config)
    for warning in warnings:
        print(f"snakefetch: {warning}", file=sys.stderr)

    specs = _module_specs(provider)
    info = _gather(specs, cfg["modules"])
    rows = _collect_rows(info, cfg, specs)
    _render(info, cfg, no_color, rows)
    return 0
