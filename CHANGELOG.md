# Changelog

All notable changes to the P2000T Teletekst Cartridge project are documented
in this file. The format is based on [Keep a Changelog].

Entries through version 0.2.0 were reconstructed from the tagged Git history
and release diffs.

## [Unreleased]

## [0.6.0] - 2026-12-29

Update **both cartridges** to use all features. The NOS decoding fix is in
the slot-2 firmware. The first update from firmware without USB support
requires the physical BOOTSEL button.

### Added

- Choose **3 - Internationale zenders** for 35 PetsciiProxy channels across
  four lists. P2WP/8 supports raw teletext, navigation links and Latin-1
  character fallbacks. Each channel keeps its own clock.
- Show a spinner during Wi-Fi connections and a status code with a Dutch
  explanation after three failed manual attempts.
- Add receive and transmit LEDs to the slot-2 board, update the manufacturing
  files and show the assembled and exploded cartridge in the README.
- Build all three release images with `make dist`. Use `make check-slot1` and
  `make flash-slot1` to check and program MultiROM bank 01 with a backup and
  readback verification. Use `make bootsel-slot2` to enter BOOTSEL over USB.
- Add offline emulator coverage for international channels, Wi-Fi failures,
  startup, keyboard input and ROM integrity.

### Changed

- Rebuild the Dutch interface with 40×24 menus, two help pages and a
  consistent key strip. The viewer runs directly from the 16 KiB ROM and
  shares screen text without a decompressor.
- Show the logo before verifying the ROM checksum. Fast boot skips the
  monitor beep and memory tests and buffers keys during verification.
- Move Archive to key `2` and international channels to `3`. Remove the P2000T
  server from the menu and ignore its saved startup setting. Keep existing
  Archive settings and custom URLs.

### Fixed

- Decode named Latin-1 characters such as `&iacute;` in NOS headlines as
  single display cells to prevent false invalid-page errors (`07`).
- Reserve separate stacks for the Pico network and mailbox cores to prevent
  memory corruption during TLS certificate verification.
- Release timed-out HTTP connections, ignore late callbacks, and prevent
  overlapping firmware version lookups during TLS cleanup.
- Validate NTP replies and correct the end of Dutch summer time in non-leap
  years, including October 2026.
- Enforce negotiated P2WP payload limits and cache errors for oversized
  responses so retries do not repeat commands.
- Report failed saves of custom URLs and automatic startup settings. Reject
  advertised subpages above 99 before automatic navigation.
- Preserve repeated characters when the emulator types a custom URL.
- Check the ROM layout, stack reserve, embedded versions and release tag
  before publishing.

## [0.5.0] - 2026-08-30

### Added

- Added a second help page with compilation date/time, compiler, release
  version, and the GitHub project address, using the same coloured headings
  and blue title/footer bands as the controls page.
- Added `L` to toggle automatic subpage looping, alongside the existing `A`
  pause/resume shortcut.
- Added P2WP/7 archive transport with hostname- and certificate-verified HTTPS;
  Archive now requires P2WP/7 rather than using unverified custom transport.
- Added stable DNS, connection, closed-connection, timeout, memory,
  content-length, and local-abort fetch errors with raw HTTP/lwIP diagnostics.
- Added TeletekstArchief.nl as a predefined source.
- Added numeric-keypad page entry, Backspace correction, and left/right arrow
  aliases for previous/next page navigation.
- Added `<`/`>` previous/next subpage navigation and native P2000T arrow glyphs
  to the on-screen help page.
- Added Shift-STOP cancellation to Wi-Fi and custom-server input.
- Added a persistent P2WP/6 60-second auto-start source setting and automatic
  next-page mode, enabled automatically after a timed start, plus a visible
  opening-screen countdown.
- Added a right-aligned live clock to the missing-page screen without allowing
  it to overwrite the error header.
- Added P2WP/5 retrieval and write-minimizing Pico flash persistence for the
  last custom server URL, including file-backed emulator flash.
- Redesigned the custom-server dialog as a three-line highlighted input panel
  with clearer guidance, controls, persistence information, and footer styling.
- Added custom HTTP(S) Teletekst servers, including DNS names,
  IPv4 addresses, optional ports/base paths, and an intentionally permissive
  custom-endpoint TLS mode for self-signed and private-CA certificates.
- Added `START`/`I` index, `?`/`R` reveal, three-state `Z` zoom, and metadata-driven
  `P`/`N` previous/next page shortcuts, with an expanded on-screen reference.
- Added P2WP/4 custom URL requests and previous/next page metadata while
  retaining P2WP/2–3 compatibility.
- Added deterministic emulator coverage for custom URL entry and shortcuts.
- Added a dependency-free Python example server with editable text or raw
  SAA5050 pages and localhost HTTP tests.
- Added backward-compatible protocol commands for Pico W/Pico 2 W generation,
  installed firmware version, and an asynchronous TLS-verified GitHub latest
  release lookup.
- Added post-login source-menu rows for cartridge, Pico, and online release
  versions, plus a build/test guard that keeps cartridge and
  firmware release numbers synchronized.
- Bundled the 4096-byte P2000T monitor ROM with the emulator and made it the
  launcher's default.
- Added a portable production firmware core shared by the Pico builds and
  emulator, with native tests for negotiation, retries, sequence conflicts,
  command validation, dispatch, and sensitive-payload erasure.

### Changed

- Renamed the cartridge header to `P2K-TELETXT` to fit its 11-character field.
- Styled the Wi-Fi profile-save and fetch-error screens with shared panels,
  separators, action hints, and version footers.
- Flattened the cartridge sources into `src` and moved its generated ROM and
  build intermediates into the root `build` directory.
- Made the Z88DK C cartridge the sole production and release ROM, removing the
  legacy monolithic assembly implementation and its duplicate build/test paths.
- Moved pause/resume from `P` to `A` so `P` can mean previous page.
- Reduced the Z88DK optimizer allocation limit to shorten C-cartridge builds.
- Made the emulator reproduce the Pico firmware's 60-second stalled-fetch
  timeout while retaining an explicit cartridge-fallback test mode.

### Fixed

- Use a continuous blue background on the Wi-Fi save screen,
  and show build time in Europe/Amsterdam with automatic CET/CEST adjustment.
- Hold automatic page navigation while subpage rotation is paused, preventing
  autorun from replacing the paused page or restarting its subpage sequence.
- Redirect monitor Shift/lock status writes into hidden video columns so they
  cannot corrupt the source-menu mosaic or overwrite a live-clock digit.
- Reassert SAA5050 graphics mode at the start of the opening mosaic, restoring
  the top stroke and preventing mosaic bytes from appearing as `P` characters
  on real hardware.
- Keep a compact live clock clear of the missing-page number-entry cells in
  the C cartridge.
- Bound Teletekst HTTP work to 60 seconds in the Pico firmware, aborting the
  active connection so a timed-out request cannot block later fetches. The
  cartridge retains a 75-second fallback for an unresponsive Pico.
- Prevent graphics-mode page headers from appearing as a row of `p` characters
  while the fetch indicator is active, and label fallback error `0x81` as
  `TIMEOUT`.
- Keep the live clock updating while subpage rotation is paused, a page number
  is being entered, or either double-height zoom view is active.
- Clear the complete auto-start setting row before drawing a shorter value, so
  cycling `ARCHIEF` to `EIGEN` or `UIT` no longer leaves stale characters.
- Keep unattended auto-page mode running: content failures skip to the next
  numeric page and transport failures retry the same page. Page 100 remains a
  visible terminal health check.
- Preserve older P2WP behavior by mapping new transport errors back to generic
  network error `0x04` in P2WP/2–6 sessions.
- Wrapped an active automatic subpage loop from its final subpage back to the
  API's default first subpage, while preserving pause and resume behavior.

## [0.4.0] - 2026-08-29

### Added

- Added a visual P2000T emulator that boots the real monitor and cartridge
  ROMs and emulates the slot-2 P2WP interface, including fixture-backed and
  live Teletekst access.
- Added headless end-to-end coverage for both NOS and P2000T Teletekst sources.
- Added Dutch date and time synchronization, local clock advancement, midnight
  calendar rollover, and source-specific clock presentation.
- Added negotiated P2WP/2–3 operation, a legacy-firmware compatibility warning,
  and a dedicated no-common-protocol error screen.

### Changed

- Reworked the opening screen around a joined native SAA5050 `P2000T
  TELETEKST` mosaic logo, a blinking start prompt, and a fixed release footer.
- Polished the Teletekst source selector with aligned choices and a complete
  one-action-per-line key reference.
- Added emulator keyboard shortcuts for the P2000T STOP key and machine reset.
- Kept the original five-byte P2WP/2 fetch status for bidirectional v0.3
  compatibility; the thirteen-byte date/time status is now explicitly P2WP/3.

## [0.3.0] - 2026-08-28

### Added

- Added a two-second timeout for a missing or unresponsive Pico interface.
- Added controls for returning to Wi-Fi selection, pausing automatic subpage
  cycling, and selecting a specific subpage.
- Added a cartridge-resident Teletekst-style help page.
- Added a fully Dutch cartridge interface.
- Added a native C replay utility that runs captured or live NOS responses
  through the same Teletekst decoder used by the Pico firmware.
- Added decoder diagnostics that distinguish invalid function arguments,
  malformed external JSON fields (`nextSubPage` and `binaryDisplay`), malformed
  page content, and unrepresentable SAA5050 rows.
- Added regression coverage for bare ampersands and source rows that change
  directly between graphics and alphabetic modes.
- Added Sphinx documentation for the hardware interface, P2WP/2 assembly use,
  and P2000T BASIC use, including a complete BASIC example.
- Added GitHub Pages build and deployment jobs and a manual workflow trigger.
- Added detailed cartridge and Pico W/Pico 2 W installation instructions.

### Changed

- Added consistent Doxygen-style contracts for all maintained C functions and
  Doxygen-compatible docstrings for the cartridge signing helper.
- Removed generated `src/*.bin` cartridge images from version control; release
  workflows continue to build and publish the signed ROM.
- Cleared the previous page number when page entry starts and reserved the
  top-right cell for the pause indicator.
- Allowed the SAA5050 row compiler to use a source glyph as a control-code
  position when a page cannot otherwise be represented. Blank cells remain
  preferred, followed by graphics cells, so alphabetic text is preserved
  whenever possible.
- Moved the protocol specification into the documentation tree and expanded
  the project README and website content.

### Fixed

- Removed page numbers from error-screen headers so they cannot interfere with
  new page entry.
- Accepted bare ampersands in NOS HTML-like content instead of treating every
  ampersand as the start of an HTML entity. This fixes pages such as 101, 102,
  and 106 when their headlines contain `Saints & Stars`.
- Prevented error 07 on pages that switch directly from mosaic graphics to
  alphabetic text without reserving a cell for an SAA5050 mode control. This
  fixes pages such as 200.

## [0.2.0] - 2026-08-21

### Added

- Added support for the P2000T service's base64 `binaryDisplay` field, allowing
  exact 960-byte SAA5050 display images to preserve flash, conceal, double
  height, separated graphics, and hold graphics attributes.
- Added an exact-display regression fixture and malformed `binaryDisplay`
  validation tests.
- Added embedded Pico firmware metadata for identification with `picotool`.
- Added separate release artifacts and documentation for Pico W and Pico 2 W.
- Added the project license, release/download links, hardware imagery, and a
  rendered schematic link.

### Changed

- Revised the PCB design to hardware revision v1.1 and removed diode D1.
- Updated the enclosure bottom model for the revised hardware.
- Updated the cartridge ROM and Pico firmware release metadata to version
  0.2.0 while retaining P2WP wire-protocol version 2.

## [0.1.0] - 2026-08-17

### Added

- Initial public release of the 16 KiB P2000T slot-1 cartridge ROM.
- Initial Raspberry Pi Pico W firmware for Wi-Fi setup and Internet-backed
  Teletekst page retrieval.
- P2WP/2 framed link protocol between the P2000T cartridge and Pico interface.
- NOS and P2000T community Teletekst source selection, subpage rotation, and
  SAA5050 display compilation.
- Encrypted Wi-Fi profile storage and automatic reconnection.
- KiCad PCB design, manufacturing outputs, enclosure models, and build/release
  automation.
