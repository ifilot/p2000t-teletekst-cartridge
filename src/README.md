# P2000T slot-1 Teletekst cartridge

The P2000T runs the whole application from a single 16 KiB ROM. The Pico in
slot 2 handles networking, persistent settings and page decoding. PORT1 owns
the Dutch menus, keyboard interaction and page presentation.

## Build and verify

Run these commands from the repository root with Python 3 and Docker installed.
The Makefile pins Z88DK 2.4 by image digest. With a matching local installation,
append `ZCC=zcc` to each make command.

```sh
make -C src verify
make -C src lint
make -C src smoke
```

- `verify` builds `build/p2wp-cartridge.bin`, checks the link map and compares
  the signed image with the linked bytes, including initialized data and
  padding. The first 16 bytes contain the monitor header and checksum.
- `lint` checks clang-format, documentation contracts and Doxygen output.
- `smoke` tests startup with the bundled Philips monitor and exercises the
  menus with a generated monitor shim and offline fixtures. Install pytest and the
  [emulator dependencies](../emulator/README.md) first.

The build reports actual ROM use, free bytes, mutable RAM and stack space in
`build/cartridge/measurements.json`. The output file is always 16,384 bytes,
including unused space filled with `0xff`.

## Execution and memory

| Address | Purpose |
| --- | --- |
| `0x1000–0x100f` | Cartridge header |
| `0x1010–0x4fff` | Startup, application code, constants, initial DATA and padding |
| `0x5000` | Video RAM, 40 visible cells per 80-byte row |
| `0x6000–0x6fff` | Monitor workspace reserved by the cartridge |
| `0x7000` upwards | BSS and initialized DATA |
| `0x9ff0` downwards | Stack with at least 1,024 bytes reserved by the link check |

`crt0.asm` initializes the stack and C runtime and moves the monitor's shift
indicator into a hidden video column. The viewer stays in ROM. No executable
code or compressed screen image needs to be unpacked at startup.

### Fast boot

The `0x58` maintenance header tells the Philips monitor to jump to `0x1010`
before the startup beep, RAM tests and cartridge check. The CRT clears the
monitor's first workspace page, sets the Shift indicator pointer and calls
`0x001b` and `0x0020` to initialize and enable the keyboard and 50 Hz clock.
It leaves cassette and printer setup to the normal monitor boot path.

The logo appears about 80 ms after reset in the 2.5 MHz emulator. SLOT1 then
checks the length and additive checksum of all 16,379 payload bytes while
the monitor queues early keypresses. A failed check displays
`ROM-controle mislukt` and stops before SLOT2 communication. As the cartridge
has already executed startup code at this point, always verify the image
before programming and check the readback afterwards.

| File | Responsibility |
| --- | --- |
| [main.c](main.c) | Opening countdown, HELLO negotiation and lifetime of the P2WP session |
| [wifi.c](wifi.c) | Saved profile, radio scan, password entry, connection attempts and recovery |
| [menu.c](menu.c) | Source selection, autostart, URL storage and four international channel lists |
| [teletekst.c](teletekst.c) | Fetches, page and subpage navigation, clock, reveal and error recovery |
| [screens.py](screens.py) | 40×24 layouts, native mosaic symbols, headers and key strips |
| [ui.c](ui.c) | Screen composition, help, key normalization and bounded text fields |
| [p2wp.c](p2wp.c) | Framing, CRC, sequence numbers, deadlines and retries |
| [platform.c](platform.c) and [platform.asm](platform.asm) | Keyboard mapping, monitor calls, video output, time and ports `0x40–0x42` |

The foreground workflows share a single response buffer. Copy any persistent
result before issuing the next command. The viewer receives four 240-byte
chunks into the same 960-byte frame used for menus. A second 960-byte buffer
keeps the last complete page so returning from help or toggling reveal
doesn't require another fetch. International channels retain their own clock.

## Editing the interface

Open the [screen gallery](../docs/port1-mockups.html) locally to review the
designs. Change the production layouts in `screens.py`. Each row specifies a
zero-based row, column and string of SAA5050 bytes. Colour and height controls
consume cells. A double-height line also occupies the row below it.

The generator writes `build/cartridge/layouts.h`. It shares repeated text at
identical positions and leaves long blank areas to the initial frame clear.
The two-byte header of each literal holds a ten-bit cell offset and six-bit
length. `compose()` copies the literals, callers add dynamic fields and
`PRESENT()` writes the complete menu. Update the coordinates in the relevant
C module when moving a counter, input field or list. The gallery is a design
reference and is never linked into the ROM.

## Sources and saved settings

| Menu key | Provider | Fetch source | Minimum P2WP |
| --- | --- | --- | --- |
| `1` | NOS | 0 | 2 |
| `2` | TeletekstArchief.nl | 3 | 7 |
| `3` | PetsciiProxy | 4 plus channel index | 8 |
| `0` | Custom URL | 2 plus length and URL | 4 |

The Pico supplies the 35 channel names through catalogue index `0xff`.
The URL editor retains up to 96 bytes for the session on P2WP/4. From P2WP/5
it reads back the flash record to confirm a save. Only use trusted custom
servers because the Pico skips certificate and hostname checks for custom HTTPS.

From P2WP/6, `A` cycles through available automatic choices. The saved byte
is independent of the menu key. Archive still saves `3`, off saves `0xff` and
the retired server setting `2` is ignored.
A key during the 60-second countdown bypasses automatic startup for that boot.
See the [keymap](../README.md#keymap) and [P2WP specification](../docs/protocol.md).
