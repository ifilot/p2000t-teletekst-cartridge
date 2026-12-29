#!/usr/bin/env python3
"""@file make_cartridge_rom.py
@brief Check the ROM link map, initialized data and stack before padding.

SPDX-License-Identifier: GPL-3.0-only
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

ROM_SIZE = 16 * 1024
ERASED_BYTE = 0xFF
RAM_START = 0x7000
STACK_TOP = 0x9FF0
STACK_RESERVE = 1024


def read_symbols(path: Path) -> dict[str, int]:
    """@brief Read hexadecimal symbol addresses from a Z88DK link map.

    @param[in] path Map emitted by the final ROM/RAM link.
    @return Symbol names mapped to absolute addresses.
    """
    return {
        name: int(value, 16)
        for name, value in re.findall(r"^(\w+)\s+= \$([0-9A-Fa-f]+)", path.read_text(), re.M)
    }


def validate_layout(code: bytes, data: bytes, symbols: dict[str, int]) -> dict:
    """@brief Validate the single ROM segment and the 16 KiB RAM layout.
    @param[in] code Resident instructions and constants.
    @param[in] data Initialized mutable data copied by the CRT.
    @param[in] symbols Link-map addresses.
    @return ROM and RAM usage in bytes.
    """
    required = {
        "RAM_Start",
        "Stack_Top",
        "__BSS_head",
        "__BSS_END_tail",
        "__DATA_head",
        "__DATA_END_tail",
        "__ROMABLE_END_tail",
        "_main",
        "_viewer",
        "_sources",
        "_wifi",
        "_p2wp_request",
    }
    if missing := required - symbols.keys():
        raise ValueError(f"Missing layout symbols: {sorted(missing)}")
    if symbols["RAM_Start"] != RAM_START or symbols["Stack_Top"] != STACK_TOP:
        raise ValueError("Unexpected 16 KiB RAM layout")
    start, end = symbols["__BSS_head"], symbols["__BSS_END_tail"]
    if start != RAM_START or not start <= end <= STACK_TOP - STACK_RESERVE:
        raise ValueError("Mutable RAM exceeds the protected stack reserve")
    if not start <= symbols["__DATA_head"] <= symbols["__DATA_END_tail"] == end:
        raise ValueError("DATA outside mutable RAM")
    if end - symbols["__DATA_head"] != len(data):
        raise ValueError("DATA length mismatch")
    used = len(code) + len(data)
    if used > ROM_SIZE:
        raise ValueError(f"Image is {used} bytes, cartridge limit is {ROM_SIZE}")
    if symbols["__ROMABLE_END_tail"] != 0x1000 + len(code):
        raise ValueError("ROM length mismatch")
    for name in ("_main", "_viewer", "_sources", "_wifi", "_p2wp_request"):
        if not 0x1010 <= symbols[name] < symbols["__ROMABLE_END_tail"]:
            raise ValueError(f"{name} must be resident in ROM")
    return dict(
        rom_used=used,
        rom_free=ROM_SIZE - used,
        mutable_ram_bytes=end - start,
        stack_reserve=STACK_RESERVE,
        ram_growth_budget=STACK_TOP - end - STACK_RESERVE,
    )


def main() -> int:
    """@brief Build one complete cartridge image from command-line inputs.

    @return Zero after writing a valid image; argparse exits on invalid input.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data",
        type=Path,
        help="initialized RAM image emitted by Z88DK's ROM memory model",
    )
    parser.add_argument("input", type=Path, help="linked Z88DK binary")
    parser.add_argument("output", type=Path, help="complete cartridge image")
    parser.add_argument("--map", type=Path, required=True, help="Z88DK link map")
    parser.add_argument("--report", type=Path, help="write validated layout measurements")
    parser.add_argument("--verify", action="store_true", help="check an existing ROM")
    args = parser.parse_args()

    code = args.input.read_bytes()
    data = args.data.read_bytes() if args.data is not None else b""
    try:
        report = validate_layout(code, data, read_symbols(args.map))
    except ValueError as error:
        parser.error(str(error))
    payload = code + data
    if len(payload) < 16 or payload[0] != 0x58:
        parser.error("linked image does not contain a P2000T cartridge header")

    image = payload + bytes([ERASED_BYTE]) * (ROM_SIZE - len(payload))
    if args.verify:
        existing = args.output.read_bytes()
        # Signing fills bytes 1..4; sign_cartridge.py verifies those separately.
        if len(existing) != ROM_SIZE or existing[:1] != image[:1] or existing[5:] != image[5:]:
            parser.error("Existing cartridge differs from the validated linked payload")
    else:
        args.output.write_bytes(image)
    if args.report is not None:
        args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"{args.output}: {len(payload)} bytes, {report['rom_free']} free, "
        f"{report['mutable_ram_bytes']} mutable RAM bytes"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
