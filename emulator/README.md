# P2000T + Teletekst cartridge emulator

This is a focused graphical P2000T emulator for the SLOT1 ROM and SLOT2 Pico W
interface developed in this repository. It uses the M2000 Z80/P2000T core and
authentic `Default.fnt` SAA5050 glyphs. SDL provides the display and keyboard.

Dependencies: CMake, Ninja, SDL2, libcurl, and a C compiler. On Debian/Ubuntu:

```sh
sudo apt install cmake ninja-build libsdl2-dev libcurl4-openssl-dev
```

Build the cartridge and emulator:

```sh
make -C src
make -C emulator
```

and run it via

```sh
emulator/run
```

From the repository root, `make run` performs both steps and starts the
emulator with the cartridge (`build/p2wp-cartridge.bin`). Extra emulator options
go in `ARGS`, and `EMUFLAGS` replaces the default `--live` network mode:

```sh
make run ARGS="--auto --auto-key H"
make run EMUFLAGS="--fixture emulator/tests/fixtures/nos-100.json"
```

The emulator presents one open network named `Emulated WiFi`; select it with
`1`, decline profile storage with `N`, then choose NOS with `1`. Choose `2` for
TeletekstArchief.nl, `3` for the international channel picker (P2WP/8), or `0`
to type a custom server URL. Use `--wifi-security 1` to try password entry
and `--wifi-security 2` to show the unsupported security screen. Regular host
letter, number, arrow, Enter, Backspace, Shift and keypad-Enter (P2000 STOP)
keys are mapped to the P2000T keyboard matrix. Press `F11` for a warm reset or
`F12` for a cold reset.

To exercise the Wi-Fi spinner and retries with the built-in test password,
run `make run ARGS="--auto --wifi-security 1 --wifi-connect-frames 1500 --wifi-result 5"`.
Each attempt stays in progress for 1,500 frames (30 emulated seconds).
The result is a [Wi-Fi status byte](../docs/protocol.md#wi-fi-provisioning).
It defaults to `2` for success. Use `--wifi-profile` to test reconnection.

Page shortcuts are `START`/`I` (page 100), `?`/`R` (reveal), arrow left/`P`
and arrow right/`N` (previous/next page), `V`
(automatic next page), `<`/`>` (previous/next subpage), `A` (pause subpages),
`S` (choose subpage), `W` (Wi-Fi),
`H` (help), and P2000 `STOP` (source selection). The host
keypad Enter key maps to `STOP`; `I` is the convenient host equivalent for
`START`.

For a cartridge with the `0x58` header, the emulator starts at the monitor's
reset vector. The startup tests use the bundled Philips monitor to check
the visible logo within five frames, keyboard input during the checksum and
rejection of corrupted images. The remaining menu tests use a small generated
monitor shim and recorded responses. Install the Python dependency once,
then run the tests from the repository root.

```sh
python3 -m pip install -r emulator/tests/requirements.txt
make test
```

Pytest captures the emulator's automatic-key trace on successful runs and
includes it in the failure report when a test fails.

It executes the production cartridge, completes negotiated P2WP HELLO, fictitious Wi-Fi
scan/connect, source selection, live-code JSON decoding, four chunk transfers,
and asserts that built-in and custom page content reached emulated video RAM.
It also exercises keypad entry, Backspace, arrows, Shift-STOP cancellation,
persisted auto-start, stale-label cleanup, P2WP/7 Archive gating, auto-page
error recovery, detailed P2WP/7 errors, the channel lists, and both help pages.

For a deterministic custom-source boot from the repository root, run:

```sh
emulator/build/p2000t-emulator \
  --monitor emulator/assets/P2000ROM.bin --cartridge build/p2wp-cartridge.bin \
  --font emulator/assets/Default.fnt \
  --fixture emulator/tests/fixtures/nos-100.json \
  --headless --auto --auto-source 0 --custom-server http://terra:8080 \
  --frames 650 --dump-screen /tmp/custom-screen.bin
```

Fixture mode tests URL entry and P2WP/5 without network access. Add
`--flash /path/to/pico-flash.bin` to retain the last custom URL across emulator
runs; the file is rewritten only when the accepted URL changes. Replace the
`--fixture` pair with `--live`, change the custom URL to
`http://127.0.0.1:8080`, and run `python3 server/server.py` in another terminal
to contact the included example server. Add
`--auto-key H`, `--auto-key RIGHT`, or `--auto-keys KP1,KP0,BACKSPACE,KP0,KP1`
to inject one or more page controls
after loading, which keeps new controls quick to test without a physical
keyboard.

The Pico side is a native simulation built around the production
`firmware/src/firmware_core.c` command processor. Consequently, negotiation,
payload validation, device/version replies, retry caching, sequence-conflict
handling, sensitive-payload erasure, and command dispatch are identical to the
real Pico firmware. The emulator supplies deterministic platform operations for
Wi-Fi, HTTP and storage; it does not simulate the RP2040/RP2350 processor,
CYW43 radio, GPIO electrical timing, or Pico SDK drivers.

Use `--p2wp-version 2` to emulate legacy firmware and exercise the cartridge's
source availability labels, or `--p2wp-version 1` to exercise the no-common-version
error screen. Without this option the emulator negotiates the current P2WP/8.
The intermediate pre-release clock firmware can be reproduced with
`--p2wp-version 2 --p2wp-status-length 9`.

Stalled fetches reproduce the Pico firmware's 60-second HTTP timeout. Pass
`--stall-fetch` (or `--stall-fetch-after N`) to exercise it. The diagnostic
`--no-firmware-fetch-timeout` switch disables that emulation so cartridge-side
75-second fallback handling can be tested independently.

The vendored M2000 core retains its upstream copyright and is GPL-3.0; see
`LICENSE` and `vendor/m2000/UPSTREAM.md`.

For automatic international channel selection, use `--auto --auto-source 3
--auto-channel 3` (ARD). Channel indices follow the cartridge preset table,
starting at zero. Use `--live` for public PetsciiProxy access, or
`--fixture emulator/tests/fixtures/petscii-100.txt` for offline decoding.
