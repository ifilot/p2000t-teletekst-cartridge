# P2000T Teletekst Cartridge

[![Latest release](https://img.shields.io/github/v/release/ifilot/p2000t-teletekst-cartridge?display_name=tag&sort=semver)](https://github.com/ifilot/p2000t-teletekst-cartridge/releases/latest)
[![Build and release](https://github.com/ifilot/p2000t-teletekst-cartridge/actions/workflows/build-and-release.yml/badge.svg?branch=master)](https://github.com/ifilot/p2000t-teletekst-cartridge/actions/workflows/build-and-release.yml)
[![License](https://img.shields.io/github/license/ifilot/p2000t-teletekst-cartridge)](LICENSE)

<p align="center">
  <img src="docs/images/p2000t-teletekst.webp" alt="P2000T Teletekst cartridge beside a CRT monitor displaying NOS Teletekst page 100" width="100%">
</p>

## Introduction

The P2000T Teletekst Cartridge brings internet-connected teletext to the Philips
P2000T. A slot-1 ROM provides the native SAA5050 user interface, while a
Raspberry Pi Pico W or Pico 2 W interface in slot 2 manages Wi-Fi and fetches
pages from NOS, international channels via PetsciiProxy,
[TeletekstArchief.nl](https://teletekstarchief.nl), or a user-supplied HTTP(S)
server. Together, they provide wireless network setup, optional
encrypted credential storage, and direct three-digit page selection on the
original computer.

This repository contains the public hardware and client side of the P2000T
Teletekst project:

- [`src/`](src/) contains the 16 KiB slot-1 cartridge client.
- [`firmware/`](firmware/) contains the slot-2 firmware for Pico W and Pico 2 W.
- [`emulator/`](emulator/) runs the slot-1 ROM with live or offline pages.
- [`docs/protocol.md`](docs/protocol.md) defines the P2WP/2–8 link protocol
  between them.
- [`docs/custom-server.md`](docs/custom-server.md) gives the small HTTP/JSON
  contract needed to host your own pages.
- [`server/`](server/) contains a dependency-free Python example server and
  editable test pages.
- [`pcb/`](pcb/) contains the KiCad hardware design and manufacturing files.
- [`enclosure/`](enclosure/) contains the enclosure and label models.

## Downloads

Download the latest release artifacts:

- [P2000T cartridge ROM (`p2wp-cartridge.bin`)](https://github.com/ifilot/p2000t-teletekst-cartridge/releases/latest/download/p2wp-cartridge.bin)
- [Raspberry Pi Pico W firmware (`p2wp-pico-w.uf2`)](https://github.com/ifilot/p2000t-teletekst-cartridge/releases/latest/download/p2wp-pico-w.uf2)
- [Raspberry Pi Pico 2 W firmware (`p2wp-pico-2-w.uf2`)](https://github.com/ifilot/p2000t-teletekst-cartridge/releases/latest/download/p2wp-pico-2-w.uf2)

## Installing the firmware

Download all required binaries from the [Downloads](#downloads) section. Turn
the P2000T off before inserting or removing either cartridge.

### Slot-1 cartridge ROM

`p2wp-cartridge.bin` is a raw, signed 16 KiB ROM image for the slot-1
Teletekst cartridge.

#### USB MultiROM (bank 01)

Turn off the P2000T, remove the MultiROM, then connect it **only to USB**.
Keep it outside the P2000T even for read-only checks. Close Cartridge Studio
so the serial port is available.

From the repository root, run `make flash-slot1` to build the latest ROM and
program bank **01**. Use `make check-slot1` to compare without writing.
Both commands require the [ROM build tools](src/README.md) and pySerial.
Under WSL, Make uses Windows Python when `py.exe` is available. Install
pySerial once with `py.exe -3 -m pip install pyserial` on Windows or WSL,
or `python3 -m pip install pyserial` in a Linux virtual environment.

With an existing `build/p2wp-cartridge.bin`, you can skip the build and
run `py -3 src/flash_slot1.py --write` directly from Windows, or
`python3 src/flash_slot1.py --write` on Linux. Omit `--write` to check only.

The script requires exactly one compatible MultiROM and checks the signed
ROM and all 16 banks. If bank 01 already matches, it skips the erase and
write. Before erasing bank 01 it saves and verifies `all-banks.bin` and
`bank-01.bin` under `build/multirom-backups/<timestamp>/`. After writing,
it verifies the new ROM and checks that every other bank is unchanged.

Wait for verification to finish. Disconnect USB, set DIP switches 1–4 to
**OFF OFF OFF ON** for bank 01, then insert the cartridge with the P2000T off.

#### Other slot-1 cartridges

1. Select the exact memory device fitted to the cartridge in its programmer or
   flashing software.
2. Load `p2wp-cartridge.bin` as a raw binary. Do not byte-swap or add a file
   header.
3. Erase the device first if its technology requires it, then program and
   verify all 16,384 bytes.
4. Disconnect the programmer and insert the cartridge into slot 1 while the
   P2000T is powered off.

If the cartridge has an integrated loader rather than a removable memory chip,
follow that cartridge's instructions and use `p2wp-cartridge.bin` as its ROM
image. Do not guess a memory-device setting: an incorrect programming voltage
or pin configuration can damage the device.

### Pico W or Pico 2 W

> [!IMPORTANT]
> The Pico W and Pico 2 W use different firmware images, and the module marking
> may be hidden inside the cartridge. When the BOOTSEL drive opens in File
> Explorer, identify the Pico by its drive name: `RPI-RP2` means Pico W and
> `RP2350` means Pico 2 W. Do not copy a firmware file until the drive name has
> been checked.

| Installed module | BOOTSEL drive | Firmware file |
| --- | --- | --- |
| Raspberry Pi **Pico W** (RP2040) | `RPI-RP2` | `p2wp-pico-w.uf2` |
| Raspberry Pi **Pico 2 W** (RP2350) | `RP2350` | `p2wp-pico-2-w.uf2` |

Turn off the P2000T and leave it off throughout the update. Connect the
Pico to your computer with a USB data cable.

#### Enter BOOTSEL without opening the enclosure

With USB-enabled firmware installed, run the following from the repository root.

```sh
make bootsel-slot2
```

On Windows you can also run `py -3 firmware/tools/bootsel_slot2.py` directly.
Add `--check` to the Python command to identify the cartridge without a reset.
The helper uses pySerial, like the [slot-1 tool](#usb-multirom-bank-01).
It looks for one USB device named `P2000T Teletekst`, sets its serial
port to 1200 baud and waits for BOOTSEL. This command leaves flash untouched.

**First installation or recovery** — Older firmware has no USB serial port.
Unplug USB, hold the Pico's **BOOTSEL** button while reconnecting the cable,
then release it when the drive appears. This also works if the application
cannot start.

#### Install the update

1. Check the drive name against the table above and copy the matching
   `.uf2` file to that drive. The drive automatically ejects and the Pico
   reboots when programming is complete.
2. Unplug the USB cable, install the slot-2 cartridge if it was removed, and
   then power on the P2000T.

BOOTSEL is stored in the Pico's read-only boot ROM, so this update method
remains available even if an earlier firmware image does not start. See the
official [Raspberry Pi drag-and-drop instructions](https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html#your-first-binaries)
for more detail.

#### Pico W versus Pico 2 W performance

Both modules provide the same cartridge features and should feel the same in
normal use. Page loading is dominated by the shared CYW43439 wireless subsystem,
Internet and server latency, and the same negotiated P2WP cartridge transport, so the
Pico 2 W's faster processor is not expected to provide a noticeable benefit
here.

## Hardware

<p align="center">
  <img src="docs/images/p2kpico.jpg" alt="Reverse side of the slot-2 board with a Raspberry Pi Pico 2 W" width="36%">
  <img src="docs/images/teletekst-assembled.jpg" alt="Assembled slot-2 cartridge with orange and white lettering and green and red LEDs" width="48%">
</p>

### Enclosure

<p align="center">
  <a href="docs/images/teletekst-exploded.jpg">
    <img src="docs/images/teletekst-exploded.jpg" alt="Exploded view of the slot-2 cartridge showing the front cover, circuit board with both LEDs, and rear shell from left to right" width="100%">
  </a>
</p>

The green receive LED (D1) and red transmit LED (D2) fit through the two
openings above the lettering. The Pico mounts on the opposite side of the board.

The renders show the [multicolour OpenSCAD enclosure](https://github.com/ifilot/p2000t-cartridges-openscad/tree/master/cartridges/teletekst).
See [`enclosure/`](enclosure/) for the earlier design with stencil lettering
([photo](docs/images/p2000t-teletekst-enclosure.jpg)).

### Circuit schematic

<p align="center">
  <a href="pcb/p2000t-pico-web-interface.svg">
    <img src="pcb/p2000t-pico-web-interface.svg" alt="P2000T Teletekst cartridge circuit schematic" width="100%">
  </a>
</p>

### PCB manufacturing

The [Gerber and drill files](pcb/GERBERS/) come from the
[KiCad PCB layout](pcb/p2000t-pico-web-interface.kicad_pcb). After changing
the board, regenerate them in KiCad before packaging. To create a ZIP from
the checked-in files, run this from the repository root.

```sh
cd pcb/GERBERS
python3 -m zipfile -c teletekst.zip *.gbr *.drl *.gbrjob
```

## Documentation

Open the [PORT1 screen gallery](docs/port1-mockups.html) locally to explore the
Dutch menus. Press any key on the opening screen to skip the countdown. After
Wi-Fi connects, choose a source with its number key.

| Key | Source | Minimum Pico protocol |
| --- | --- | --- |
| `1` | NOS Teletekst | P2WP/2 |
| `2` | TeletekstArchief.nl | P2WP/7 |
| `3` | Internationale zenders via PetsciiProxy | P2WP/8 |
| `0` | Eigen server | P2WP/4 |

During Wi-Fi setup, a rotating dot in the blue strip shows that the cartridge
is polling the Pico. After three failed manual attempts, check **Wifi-status**
on the error screen. Press `O` to scan again.

| Wifi-status | Meaning |
| --- | --- |
| `00` | The Pico reported a disconnected link. |
| `01` | SLOT1 stopped waiting while the Pico still reported a connection in progress. |
| `03` | The Pico could no longer find the selected network. |
| `04` | Authentication failed. Check the password and security mode. |
| `05` | The Pico reported a connection failure or timeout. This can happen while joining the network or waiting for an IP address. |
| `80` | SLOT1 could not confirm the command or read a valid status from SLOT2. |

On the source menu, press `A` to cycle through **Uit**, **NOS**, **Archief**
and **Eigen server**. P2WP/6 or later saves this choice. Leave the opening
screen untouched for 60 seconds to start the saved source with automatic page
advance. Existing Archive settings carry over. A saved choice for the retired
P2000T server behaves as **Uit**. International channels require a separate
channel selection.

Choose **1 - NOS TELETEKST** for `https://teletekst-data.nos.nl`. For example,
page 101 is available at `https://teletekst-data.nos.nl/json/101-0`; the NOS
source already uses this service, so no custom server URL is needed.

Choose **3 - Internationale zenders** for the channels at
[`http://petsciiproxy.nl:8080`](http://petsciiproxy.nl:8080). Use `P`/`N` or the
arrow keys to browse four lists, `1`–`9` to select a channel, and `STOP` to
return. The 35 presets include ARD, ZDF, ORF, Ceefax, Teefax, Nordic and Swiss
services, and community channels. This requires updated Pico firmware supporting
P2WP/8. Channel selection lasts for the session; the saved custom URL and
autostart choice are preserved. Availability depends on the upstream service;
MTVA is omitted because upstream lists it as offline. Accented letters use
Viewdata fallbacks where the P2000T character set cannot display them.
The cartridge date/time overlay is disabled for these channels so their own
header clock remains visible.

### Keymap

The on-screen help uses the P2000T's native `←` and `→` display glyphs for the
physical arrow keys. Those arrows and `P`/`N` select pages. The literal `<` and
`>` keys select the previous and next subpage; `S` selects one directly and `A`
pauses or resumes automatic rotation. `L` also toggles this subpage looping.
While paused, automatic page navigation also waits, keeping the displayed
page and subpage fixed until you resume.

| Context | Key | Action |
| --- | --- | --- |
| Page | `100`–`899` | Type three digits to fetch a page; Backspace edits an unfinished number |
| Page | `START` or `I` | Go to index page 100 |
| Page | `←` or `P`; `→` or `N` | Follow the server's previous/next-page link |
| Page | `<`; `>` | Fetch the numerically previous/advertised next subpage |
| Page | `S` | Select a subpage (`00` asks for the default subpage) |
| Page | `L` / `A` | Toggle automatic subpage looping (pause/resume) |
| Page | `V` | Toggle automatic next-page mode |
| Page | `?` or `R` | Reveal or conceal hidden text |
| Page | `H` | Open help. Press `2` for build information or another key to return |
| Page | `W` | Return to Wi-Fi setup |
| Page | `STOP` | Return to source selection |
| Source menu | `1`, `2`, `3`, or `0` | Choose NOS, Archive, international channels, or a custom server |
| Source menu | `A` | Cycle the persistent 60-second auto-start source |
| Source menu | `H` | Open the on-screen help page |
| Input dialog | Backspace | Delete the last character or digit |
| Input dialog | `STOP` or Shift-`STOP` | Cancel Wi-Fi or custom-server input |

The main number row and numeric keypad both work for page and subpage entry.

Choose **0 - EIGEN SERVER** to enter an `http://` or `https://` URL of up to 96
characters, including an optional port and base path. The address is retained
in Pico flash and is filled in the next time this dialog opens. Flash is only
updated when the address changes. See [Hosting a custom Teletekst
server](docs/custom-server.md) for the required routes and response fields.

> [!WARNING]
> Certificate and hostname verification is disabled for a custom HTTPS server,
> so self-signed and private-CA certificates work. Use only a server and network
> you trust. NOS and Archive use verified HTTPS. Archive
> requires P2WP/7 so it always uses the dedicated, verified transport.

[`docs/protocol.md`](docs/protocol.md) is the canonical P2WP/2–8 interface
specification. The Sphinx documentation also includes a
[P2000T BASIC](docs/basic.rst) client guide.

Pushes to `master` publish the rendered documentation to
[GitHub Pages](https://ifilot.github.io/p2000t-teletekst-cartridge/). Manual
deployment is also available from the GitHub Actions page. Before the first
deployment, select **GitHub Actions** as the publishing source under
**Settings → Pages**.

Build the HTML documentation with:

```sh
python3 -m pip install -r docs/requirements.txt
make -C docs html
```

## Compilation

### Quick start

From the repository root, `make run` builds the emulator and cartridge and
boots it in the emulator. This needs the dependencies listed in
[`emulator/README.md`](emulator/README.md). Append emulator options with
`ARGS`, for example `make run ARGS="--p2wp-version 2"`, or replace the network
mode with `EMUFLAGS`.

To build the cartridge ROM and firmware for both Pico W and Pico 2 W, run:

```sh
make dist
```

This produces `build/p2wp-cartridge.bin`, `build/p2wp-pico-w.uf2`, and
`build/p2wp-pico-2-w.uf2`. It requires Docker for the pinned Z88DK toolchain,
Python 3, CMake, Ninja, the ARM cross-compiler (`arm-none-eabi-gcc`), and a
Raspberry Pi Pico SDK with submodules checked out and `PICO_SDK_PATH` pointing
to it. The release workflow uses SDK 2.1.1. The emulator is not required.

To select a Python interpreter explicitly (for example, to bypass a pyenv
shim), use `make dist PYTHON=/usr/bin/python3`.

### Cartridge

Build the production C cartridge in the pinned Z88DK Docker toolchain and run
its emulator integration test with:

```sh
make -C src verify
make -C src smoke
```

The 16 KiB image in `build/p2wp-cartridge.bin` runs directly from ROM. The
build records free ROM space and RAM use in `build/cartridge/measurements.json`. See
[`src/README.md`](src/README.md) for its architecture and memory map.

### PICO Firmware

Run `make firmware` from the repository root to build both firmware variants
with the release filenames listed above.

Build the firmware with `cmake -S firmware -B firmware/build -G Ninja` followed
by `cmake --build firmware/build`; this requires `PICO_SDK_PATH` to point to a
Raspberry Pi Pico SDK.

#### Firmware stack layout

Core 0 runs Wi-Fi, lwIP and TLS; core 1 handles the P2000T mailbox. Keep the
network stack at **8 KiB or larger**, separately reserved in main RAM, and the
mailbox stack at **4 KiB or larger** in its scratch bank. The build adapts the
SDK linker script in [`firmware/cmake/network_stack.cmake`](firmware/cmake/network_stack.cmake),
limits heap growth below the network stack, checks the layout at link time,
and enables SDK stack guards on both cores. Review this adaptation when
upgrading the Pico SDK; configuration fails if the expected linker layout changes.

The original SDK default gave core 0 a 2 KiB stack reservation in a 4 KiB
scratch bank adjacent to the mailbox stack. ARM compiler analysis found an
ECDSA certificate-verification path using about 4,144 bytes on Pico W,
compared with about 3,688 bytes on Pico 2 W. An HTTPS request on the original layout
could take this path and overwrite the mailbox stack on Pico W,
causing cartridge timeout `81` and subsequent "PICO W niet gevonden" errors.
A P2000T reset does not reset the Pico. Increasing only a timeout or the
stack-size macro without fixing the linker reservation does not address this.

When changing TLS configuration, compiler flags, or the SDK, check stack use
on **both boards**, including the nested ECDSA/internal-DRBG path. Host HTTP
recovery tests stub TLS and cannot detect this overflow. Hardware validation
should repeat NOS → STOP → Archive → STOP → NOS, starting with a fully
power-cycled Pico, and confirm that page fetching and the local link remain
responsive. Also test selecting Archive first after power-on.

The host-side replay tool fetches a live NOS response and passes it through the
same size limit and JSON-to-SAA5050 decoder as the Pico firmware:

```sh
firmware/tools/replay-nos-page 101
firmware/tools/replay-nos-page 200-2
```

For a saved response, build with `make -C firmware/tools` and run
`firmware/tools/teletekst-replay PAGE response.json [screen.bin]`. Failures are
reported as the Pico's `06`/`07` code plus the rejected decoder stage or row,
which makes captured API responses suitable as regression fixtures.

Press `H` followed by `2` to check the cartridge version, build time and
compiler. Both cartridge and Pico artifacts use the repository's canonical
`VERSION` value. Hosts can query Pico hardware and firmware versions through
`DEVICE_INFO` and request a release lookup via `VERSION_CHECK_START`.

The cartridge's green LED (D1, GPIO27) indicates received network traffic
(download/RX); the red LED (D2, GPIO28) indicates transmitted network traffic
(upload/TX). Both start off and light for 75 ms after activity, extending the
pulse when more packets arrive. Sustained traffic can keep an LED lit. These
indicators cover all station network traffic, including DNS, time synchronization,
and TCP acknowledgements, so both LEDs can light during a page download.

The emulator directly compiles the firmware's portable production command
processor. Its end-to-end cartridge tests therefore cover the same protocol
negotiation, validation, retry/sequence rules, device information, and command
dispatch used on the Pico. Deterministic host adapters replace only GPIO,
CYW43 Wi-Fi, network timing, and flash hardware.
