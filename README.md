# snakefetch
![Example](img/image.png)

yet another fetch app, written in Python

## Installation
requires Python 3.11+ (tested on 3.13)
```
git clone https://github.com/Lennichijou/snakefetch.git
cd snakefetch
pip install .
snakefetch
```
or run without installing: `python -m snakefetch`. For development: `pip install -e .`.

## Configuration
config is optional TOML. location:

| OS | path |
|---|---|
| Windows | `%APPDATA%\snakefetch\config.toml` |
| Linux/MSYS2 | `~/.config/snakefetch/config.toml` (or `$XDG_CONFIG_HOME`) |

Override with `SNAKEFETCH_CONFIG=path/to/config.toml` or `--config`.
`NO_COLOR` env var and `--no-color` disable ANSI colors.

example `config.toml`:
```toml
accent = "bright_cyan"      # black..white, bright_black..bright_white
bold = true
separator = ": "
show_swatch = true
modules = ["os", "kernel", "shell", "python", "uptime", "mainboard", "cpu", "gpu", "ram", "disks", "locale", "battery"]  # subset
hide_disks = ["D:", "E:"]   # drive letters on Windows, mount points on Linux
```

inspired by other tools featured on awesome-fetch list
