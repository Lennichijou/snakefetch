"""CLI entry point and rendering."""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from . import color, config
from . import core


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure") and (sys.stdout.encoding or "").lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(errors="replace")


def _gather(provider, wanted: list[str]) -> dict[str, object]:
    jobs: dict[str, object] = {
        "username": core.username,
        "hostname": core.hostname,
        "os_name": provider.os_info,
        "kernel": provider.kernel_version,
        "py_version": core.python_version,
        "cpu": provider.cpu_info,
        "ram": provider.ram_usage,
        "uptime": provider.uptime,
    }
    extras = {
        "shell": {"shell_info": provider.shell_info},
        "mainboard": {"mb_name": provider.motherboard_name, "mb_vendor": provider.motherboard_vendor},
        "gpu": {"gpu": provider.gpu_info},
        "disks": {"disks": provider.disk_info},
        "locale": {"locale_info": provider.locale_info},
        "battery": {"battery": provider.battery_info},
    }
    for module in wanted:
        jobs.update(extras.get(module, {}))

    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as pool:
        futures = {key: pool.submit(fn) for key, fn in jobs.items()}
        return {key: future.result() for key, future in futures.items()}


def _hidden_disk(item: tuple[str, str, str], hidden: set[str]) -> bool:
    device, mount, _ = item
    if os.name == "nt":
        return device[:2].upper() in hidden or mount[:2].upper() in hidden
    return device in hidden or mount in hidden


def _collect_rows(info: dict, cfg: dict) -> list[tuple[str, object]]:
    rows: list[tuple[str, object]] = [
        ("OS", info["os_name"]),
        ("Kernel", info["kernel"]),
    ]
    if info.get("shell_info"):
        rows.append(("Shell", info["shell_info"]))
    rows.append(("Python Version", info["py_version"]))
    rows.append(("Uptime", info["uptime"]))
    if info.get("mb_vendor") is not None:
        rows.append(("Mainboard Vendor", info["mb_vendor"]))
    if info.get("mb_name") is not None:
        rows.append(("Mainboard Model Name", info["mb_name"]))
    rows.append(("CPU", info["cpu"]))
    if info.get("gpu") is not None:
        rows.append(("GPU", info["gpu"]))
    rows.append(("RAM", info["ram"]))

    hidden = set(cfg["hide_disks"])
    for device, mount, stats in info.get("disks", []):
        if not _hidden_disk((device, mount, stats), hidden):
            rows.append((f"Disk ({device})", stats))

    if info.get("locale_info") is not None:
        rows.append(("Locale", info["locale_info"]))
    if info.get("battery") is not None:
        rows.append(("Battery", info["battery"]))
    return rows


def _make_label(cfg: dict, no_color: bool):
    separator = cfg["separator"]
    if no_color:
        def label(text):
            return f"{text}{separator}"
        return label

    accent = color.resolve(cfg["accent"])
    bold = "\033[1m" if cfg["bold"] else ""

    def label(text):
        return f"{accent}{bold}{text}\033[0m{separator}"
    return label


def _print_swatch() -> None:
    print("")
    for value in color.Colors:
        print(f"{value.value}███", end="")
    print()
    for value in color.IntenseColors:
        print(f"{value.value}███", end="")
    print()


def _render(info: dict, cfg: dict, no_color: bool) -> None:
    label = _make_label(cfg, no_color)
    header = "" if no_color else color.resolve(cfg["accent"])
    header_bold = "\033[1m" if header and cfg["bold"] else ""
    who = f"{info['username']}@{info['hostname']}"

    print("")
    print(f"{header}{header_bold}{who}")
    print("=" * len(who))
    for name, value in _collect_rows(info, cfg):
        print(f"{label(name)}{value}")

    if cfg["show_swatch"] and not no_color:
        _print_swatch()

    print("\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="yafetch", description="yet another fetch app")
    parser.add_argument("--config", help="path to config.toml (default: auto)")
    parser.add_argument("--no-color", action="store_true",
                        help="disable ANSI colors (also respects the NO_COLOR env var)")
    args = parser.parse_args(argv)

    _configure_stdout()
    no_color = args.no_color or bool(os.environ.get("NO_COLOR"))
    cfg = config.load(args.config)

    if core.provider is None:
        print(f"yafetch: unsupported platform: {core.SYSTEM}", file=sys.stderr)
        return 1

    info = _gather(core.provider, cfg["modules"])
    _render(info, cfg, no_color)
    return 0
