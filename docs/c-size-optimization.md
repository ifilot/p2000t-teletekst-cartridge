<!-- SPDX-License-Identifier: GPL-3.0-only -->

# Slot-1 ROM and RAM budgets

The P2000T runs the viewer and all menus directly from the 16 KiB cartridge
at `0x1000–0x4fff`. The monitor enters the cartridge at `0x1010` using the
`0x58` header. The cartridge displays the logo and checks the signed payload
before it communicates with slot 2.

## Measure a change

Run these commands from the repository root with Python 3 and Docker installed.
The Makefile pins the Z88DK toolchain so measurements are comparable.

```sh
make -C src verify
cat build/cartridge/measurements.json
```

The ROM file always occupies 16,384 bytes. The build fills unused space with
`0xff` before signing. Compare the report before and after each change.

| Field | What it measures in bytes |
| --- | --- |
| `rom_used` | Header, linked code, constants and the initial values of writable data |
| `rom_free` | Space left in the cartridge after those bytes |
| `mutable_ram_bytes` | Zero-initialized and initialized variables starting at `0x7000` |
| `stack_reserve` | Minimum space protected below the stack top at `0x9ff0` |
| `ram_growth_budget` | Space left for variables after reserving the stack |

Initialized variables cost space in both ROM and RAM. The build checks the
link map, enforces a 1,024-byte stack reserve and compares the signed image
with the linked payload. It also checks the length and checksum. The stack
reserve is a link-time allowance. It does not measure peak stack usage.

## Find where the bytes went

For a menu change, inspect `build/cartridge/layouts.h`. The generator in
`src/screens.py` shares repeated text at identical screen positions and
leaves blank regions to the initial screen clear. Moving a label can turn a
shared string into two separate entries. For code changes, inspect
`build/cartridge/p2wp-cartridge.map` and the generated `*-c.asm` files in
the same directory.

After changing a layout or the startup code, run `make -C src smoke` to
exercise the ROM in the emulator. The
[slot-1 guide](https://github.com/ifilot/p2000t-teletekst-cartridge/blob/develop/src/README.md)
covers dependencies, the memory map and how to edit screen layouts.

## Earlier experiments

The [split-runtime measurements at revision 061bbbf](https://github.com/ifilot/p2000t-teletekst-cartridge/blob/061bbbf9cc448373599c4c7f8876cdbde37e52c9/docs/c-size-optimization.md)
describe the previous LZ4 and ZX0 experiments. Use that revision to reproduce
them. The current build needs no decompressor.
