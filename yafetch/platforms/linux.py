"""Linux (and MSYS2/Cygwin) provider: /proc, /sys and friends."""
import os
import platform
import shutil

from .. import core

_PHYSICAL_FS = {
    "ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "jfs",
    "reiserfs", "bcachefs", "vfat", "exfat", "ntfs", "ntfs3", "fuseblk",
}

_CPU_NAME_KEYS = ("model name", "Model Name", "Hardware", "Model")


def _os_release() -> dict[str, str]:
    fields = {}
    contents = core.read_file("/etc/os-release")
    if contents:
        for line in contents.splitlines():
            key, sep, value = line.partition("=")
            if sep:
                fields[key.strip()] = value.strip().strip('"')
    return fields


def os_info() -> str | None:
    pretty = _os_release().get("PRETTY_NAME")
    if pretty:
        return pretty
    uname = os.uname()
    return f"{uname.sysname} {uname.release}"


def kernel_version() -> str | None:
    return platform.release()


def cpu_info() -> str | None:
    contents = core.read_file("/proc/cpuinfo")
    if not contents:
        return None
    for line in contents.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() in _CPU_NAME_KEYS:
            return value.strip()
    return None


def _meminfo_fields() -> dict[str, int]:
    fields: dict[str, int] = {}
    contents = core.read_file("/proc/meminfo")
    if not contents:
        return fields
    for line in contents.splitlines():
        key, _, rest = line.partition(":")
        if rest.strip():
            fields[key.strip()] = int(rest.strip().split()[0])
    return fields


def ram_usage() -> str | None:
    fields = _meminfo_fields()
    total = fields.get("MemTotal", 0)
    if not total:
        return None
    available = fields.get("MemAvailable", fields.get("MemFree", 0))
    used = (total - available) * 1024
    return core.format_usage(used, total * 1024)


def uptime() -> str | None:
    contents = core.read_file("/proc/uptime")
    if not contents:
        return None
    return core.format_uptime(float(contents.split()[0]))


def _battery_state_label(status: str) -> str:
    if status in ("charging", "full"):
        return "AC Connected"
    if status == "discharging":
        return "Discharging"
    return "Unknown state"


def battery_info() -> str | None:
    try:
        supplies = sorted(os.listdir("/sys/class/power_supply"))
    except OSError:
        return None
    for name in supplies:
        base = f"/sys/class/power_supply/{name}"
        if core.read_file(f"{base}/type") != "Battery":
            continue
        capacity = core.read_file(f"{base}/capacity")
        if not capacity:
            continue
        status = (core.read_file(f"{base}/status") or "Unknown").lower()
        return f"{capacity}% [{_battery_state_label(status)}]"
    return None


def disk_info() -> list[tuple[str, str, str]]:
    parts = []
    seen: set[str] = set()
    contents = core.read_file("/proc/mounts") or ""
    for line in contents.splitlines():
        fields = line.split()
        if len(fields) < 3:
            continue
        device, mount, fstype = fields[0], fields[1].replace("\\040", " "), fields[2]
        if fstype not in _PHYSICAL_FS or not device.startswith("/dev"):
            continue
        if mount in seen:
            continue
        try:
            usage = shutil.disk_usage(mount)
        except OSError:
            continue
        if usage.total == 0:
            continue
        seen.add(mount)
        percent = usage.used / usage.total * 100
        stats = core.format_disk_stats(
            core.byte_convert(usage.used), core.byte_convert(usage.total),
            percent, fstype,
        )
        parts.append((device, mount, stats))
    return parts


def gpu_info() -> str | None:
    raw = core.run_command(["lspci", "-d", "::0300"])
    if not raw:
        return None
    gpus = [line.split(": ", 1)[-1].strip() for line in raw.splitlines() if ": " in line]
    return ", ".join(gpus) or None


def motherboard_name() -> str | None:
    return core.read_file("/sys/devices/virtual/dmi/id/board_name")


def motherboard_vendor() -> str | None:
    return core.read_file("/sys/devices/virtual/dmi/id/board_vendor")


def shell_info() -> str | None:
    shell = os.environ.get("SHELL")
    if not shell:
        return None
    output = core.run_command([shell, "--version"])
    if output:
        return output.splitlines()[0]
    return None


def locale_info() -> str | None:
    name = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    return name.partition(".")[0] or None
