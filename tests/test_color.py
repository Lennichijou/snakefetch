"""Tests for the ANSI palette."""
from snakefetch import color


def test_resolve_exact():
    assert color.resolve("magenta") == "\033[35m"


def test_resolve_case_insensitive():
    assert color.resolve("BRIGHT_CYAN") == "\033[96m"


def test_resolve_unknown_is_empty():
    assert color.resolve("pink") == ""
    assert color.resolve("") == ""


def test_palette_contents():
    assert len(color.PALETTE) == 16
    assert set(color.PALETTE) == (
        {c.name.lower() for c in color.Colors}
        | {f"bright_{c.name.lower()}" for c in color.IntenseColors}
    )


def test_no_module_loop_variable_leak():
    assert not hasattr(color, "_color")
