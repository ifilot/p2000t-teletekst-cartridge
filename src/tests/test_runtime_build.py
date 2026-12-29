"""Regression checks for the ROM boundaries and screen definitions."""

from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from make_cartridge_rom import validate_layout
from screens import layouts, emit


@pytest.fixture
def layout():
    symbols = {
        "RAM_Start": 0x7000,
        "Stack_Top": 0x9FF0,
        "__BSS_head": 0x7000,
        "__BSS_END_tail": 0x7FC3,
        "__DATA_head": 0x7FC0,
        "__DATA_END_tail": 0x7FC3,
        "__ROMABLE_END_tail": 0x1100,
        "_main": 0x1050,
        "_viewer": 0x1060,
        "_wifi": 0x1070,
        "_sources": 0x1090,
        "_p2wp_request": 0x10A0,
    }
    return dict(code=b"\x5e" + bytes(255), data=bytes(3), symbols=symbols)


def test_valid_layout(layout):
    report = validate_layout(**layout)
    assert report["stack_reserve"] == 1024
    assert report["ram_growth_budget"] == 0x9FF0 - 0x7FC3 - 1024
    assert report["mutable_ram_bytes"] == 4035
    assert report["rom_used"] == 259
    assert report["rom_free"] == 16384 - 259


@pytest.mark.parametrize(
    "symbol,value,error",
    [
        ("Stack_Top", 0xDFF0, "16 KiB"),
        ("__BSS_END_tail", 0x9BF1, "stack reserve"),
        ("__BSS_head", 0x6FFF, "stack reserve"),
        ("__ROMABLE_END_tail", 0x1101, "ROM length"),
        ("__DATA_head", 0x7FC1, "DATA length"),
        ("__DATA_END_tail", 0x8001, "outside"),
        ("_viewer", 0x8000, "resident"),
        ("_wifi", 0x1000, "resident"),
        ("_main", 0x1100, "resident"),
        ("_sources", 0x7F00, "resident"),
    ],
)
def test_bad_layout(layout, symbol, value, error):
    layout["symbols"][symbol] = value
    with pytest.raises(ValueError, match=error):
        validate_layout(**layout)


def test_exact_fit_includes_initialized_data(layout):
    layout.update(code=bytes(16381))
    layout["symbols"]["__ROMABLE_END_tail"] = 0x4FFD
    assert validate_layout(**layout)["rom_free"] == 0
    layout["code"] += b"!"
    with pytest.raises(ValueError, match="cartridge limit"):
        validate_layout(**layout)


def test_missing_map_symbol(layout):
    layout["symbols"].pop("_viewer")
    with pytest.raises(ValueError, match="Missing layout"):
        validate_layout(**layout)


def test_screens_fit_without_overlapping_rows():
    emit()
    for name, rows in layouts.items():
        used = set()
        for y, x, text in rows:
            cells = set(range(y * 40 + x, y * 40 + x + len(text)))
            if "\r" in text:
                cells.update(range((y + 1) * 40, (y + 2) * 40))
            assert not used.intersection(cells), (name, y)
            used.update(cells)
