#!/usr/bin/env python3
"""Boot the Z88DK cartridge and verify C and monitor-call execution."""

from pathlib import Path
import base64
import json
import subprocess
import tempfile
import runpy
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
EMU = ROOT / "emulator"
CARTRIDGE = ROOT / "build" / "p2wp-cartridge.bin"
LAYOUTS = runpy.run_path(str(ROOT / "src/screens.py"))["layouts"]


def layout(name: str) -> bytes:
    """Reference display before the generator packs the literal row table."""
    result = bytearray(b" " * 960)
    for row, col, text in LAYOUTS[name]:
        start = row * 40 + col
        result[start:start+len(text)] = text.encode("ascii")
    return bytes(result)


def run_emulator(
    binary: Path,
    monitor: Path,
    screen: Path,
    frames: int,
    inject_key: bool,
    protocol_version: int = 0,
    saved_profile: bool = False,
    wifi_security: int = 0,
    wifi_connect_frames: int = 0,
    wifi_result: int = 2,
    sources: Path | None = None,
    pages: Path | None = None,
    fetches: Path | None = None,
    auto_keys: str | None = None,
    password_visible: bool = False,
    pause_frame: int | None = None,
    resume_frame: int | None = None,
    fixture: Path | None = None,
    auto_source: int | None = None,
    auto_channel: int | None = None,
    custom_server: str | None = None,
    flash: Path | None = None,
    auto_source_cycles: int = 0,
    wait_opening: bool = False,
    fail_page: int = 0,
    fail_error: int = 0,
    repeat_fixture_subpage: bool = False,
    stall_fetch: bool = False,
    stall_fetch_after: int | None = None,
    firmware_fetch_timeout: bool = True,
    clock_valid: bool = True,
    cartridge: Path = CARTRIDGE,
    pixels: Path | None = None,
) -> bytes:
    command = [
        str(binary),
        "--monitor",
        str(monitor),
        "--cartridge",
        str(cartridge),
        "--fixture",
        str(fixture or EMU / "tests" / "fixtures" / "nos-100.json"),
        "--font",
        str(EMU / "assets" / "Default.fnt"),
        "--headless",
        "--frames",
        str(frames),
        "--dump-screen",
        str(screen),
        "--dump-ram",
        str(screen.with_suffix(".ram")),
    ]
    if pixels is not None:
        command.extend(("--dump-frame", str(pixels)))
    if inject_key:
        command.append("--auto")
    if repeat_fixture_subpage:
        command.append("--fixture-repeat-subpage")
    if stall_fetch:
        command.append("--stall-fetch")
    if stall_fetch_after is not None:
        command.extend(("--stall-fetch-after", str(stall_fetch_after)))
    if not firmware_fetch_timeout:
        command.append("--no-firmware-fetch-timeout")
    if not clock_valid:
        command.append("--clock-invalid")
    if auto_source is not None:
        command.extend(("--auto-source", str(auto_source)))
    if auto_channel is not None:
        command.extend(("--auto-channel", str(auto_channel)))
    if custom_server is not None:
        command.extend(("--custom-server", custom_server))
    if flash is not None:
        command.extend(("--flash", str(flash)))
    if auto_source_cycles:
        command.extend(("--auto-source-cycles", str(auto_source_cycles)))
    if wait_opening:
        command.append("--auto-wait-opening")
    if fail_page:
        command.extend(("--fail-page", str(fail_page),
                        "--fail-error", str(fail_error)))
    if protocol_version != 0:
        command.extend(("--p2wp-version", str(protocol_version)))
    if saved_profile:
        command.append("--wifi-profile")
    if wifi_security:
        command.extend(("--wifi-security", str(wifi_security)))
    if wifi_connect_frames:
        command.extend(("--wifi-connect-frames", str(wifi_connect_frames)))
    if wifi_result != 2:
        command.extend(("--wifi-result", str(wifi_result)))
    if password_visible:
        command.append("--wifi-password-visible")
    if sources is not None:
        command.extend(("--dump-sources", str(sources)))
    if pages is not None:
        command.extend(("--dump-pages", str(pages)))
    if fetches is not None:
        command.extend(("--dump-fetches", str(fetches)))
    if auto_keys is not None:
        command.extend(("--auto-keys", auto_keys))
    if pause_frame is not None:
        command.extend(("--auto-pause-frame", str(pause_frame)))
    if resume_frame is not None:
        command.extend(("--auto-resume-frame", str(resume_frame)))
    subprocess.run(
        command,
        check=True,
    )
    ram = screen.with_suffix(".ram").read_bytes()
    assert len(ram) == 16 * 1024
    # No RAM code. Check the entire unused region up to the stack reserve.
    report = json.loads((ROOT / "build/cartridge/measurements.json").read_text())
    assert not any(ram[0x1000 + report["mutable_ram_bytes"]:0x3BF0])
    return screen.read_bytes()


def test_build_timestamp_timezone() -> None:
    timestamp = runpy.run_path(str(ROOT / "src/build_info.py"))["build_timestamp"]
    for utc, expected in (
        ("2026-01-15T12:00:00", "15-01-2026 13:00 CET"),
        ("2026-07-15T12:00:00", "15-07-2026 14:00 CEST"),
        ("2026-03-29T00:59:00", "29-03-2026 01:59 CET"),
        ("2026-03-29T01:00:00", "29-03-2026 03:00 CEST"),
        ("2026-10-25T00:59:00", "25-10-2026 02:59 CEST"),
        ("2026-10-25T01:00:00", "25-10-2026 02:00 CET"),
    ):
        assert timestamp(datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)) == expected


def test_cartridge_end_to_end() -> None:
    assert CARTRIDGE.read_bytes()[0] == 0x58
    assert CARTRIDGE.read_bytes()[5:16] == b"P2K-TELETXT"
    with tempfile.TemporaryDirectory(prefix="p2000t-cartridge-") as directory:
        temp = Path(directory)
        build = temp / "build"
        monitor = temp / "monitor.bin"

        subprocess.run(
            ["cmake", "-S", str(EMU), "-B", str(build), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release"],
            check=True,
        )
        subprocess.run(["cmake", "--build", str(build)], check=True)
        subprocess.run(
            ["python3", str(EMU / "tests" / "make_monitor.py"), str(monitor)],
            check=True,
        )

        # Start at reset with the Philips ROM. Five frames are 100 ms.
        # Check actual pixels too, since VRAM can be ready while video is blank.
        binary = build / "p2000t-emulator"
        philips = EMU / "assets" / "P2000ROM.bin"
        pixels = temp / "opening.argb"
        opening = run_emulator(binary, philips, temp / "reset.bin", 5, False, pixels=pixels)
        assert opening == layout("OPENING")
        rendered = pixels.read_bytes()
        assert len(set(memoryview(rendered).cast("I"))) > 1
        # A key pressed during the checksum must survive in the monitor FIFO.
        early = run_emulator(binary, philips, temp / "early.bin", 100, True)
        assert b"Kies een bron" in early

        # A saved profile and a manually entered PSK use the same spinner.
        # Check that it moves without overwriting the attempt or the footer.
        for saved, start in [(True, 30), (False, 95)]:
            samples = [
                run_emulator(binary, philips, temp / "joining.bin", start + delta, True,
                             saved_profile=saved, wifi_security=1, wifi_connect_frames=100)
                for delta in (0, 7)
            ]
            pos = 22 * 40 + 34
            for screen in samples:
                assert b"Verbinding maken..." in screen if saved else b"Poging 1 van 3" in screen
                assert b"Even geduld..." in screen
                assert screen[pos] == 23 and screen[pos + 2:pos + 4] == bytes([25, 7])
            assert samples[0][pos + 1] != samples[1][pos + 1]

        for status, message in [(3, b"Netwerk niet gevonden"), (4, b"Aanmelding geweigerd"),
                                (5, b"Mislukt of time-out")]:
            error = run_emulator(binary, philips, temp / "wifi-error.bin", 330, True,
                                 wifi_security=1, wifi_connect_frames=55, wifi_result=status)
            assert message in error and f"Wifi-status {status:02X}".encode() in error
            assert b"password" not in (temp / "wifi-error.ram").read_bytes()

        for offset in (1, 3, 5, 16383):
            image = bytearray(CARTRIDGE.read_bytes())
            image[offset] ^= 1
            corrupt = temp / "corrupt.bin"
            corrupt.write_bytes(image)
            error = run_emulator(binary, philips, temp / "bad.bin", 100, True, cartridge=corrupt)
            assert b"ROM-controle mislukt" in error

        # Exercise each picker page, including its short final page, through
        # real cartridge execution and the production raw Teletext decoder.
        for channel in (0, 9, 18, 27, 34):
            international = run_emulator(
                build / "p2000t-emulator", monitor,
                temp / f"channel-{channel}.bin", 650, True,
                auto_source=3, auto_channel=channel,
                fixture=EMU / "tests" / "fixtures" / "petscii-100.txt",
            )
            assert b"PetsciiProxy fixture" in international
            # Keep the provider header intact across fetches and live clock ticks.
            assert international[:40] == b"PROVIDER 03 OCT 2026 21:00:00".ljust(40)

        cancelled_picker = run_emulator(
            build / "p2000t-emulator", monitor, temp / "picker-cancel.bin",
            650, True, auto_source=3,
            fixture=EMU / "tests" / "fixtures" / "petscii-100.txt",
            auto_keys="STOP,3,N,STOP",
        )
        assert b"Kies een bron" in cancelled_picker
        old_picker = run_emulator(
            build / "p2000t-emulator", monitor, temp / "picker-old.bin",
            650, True, auto_source=3, protocol_version=7,
        )
        assert b"Kies een bron" in old_picker
        assert b"P2WP/8" in old_picker
        assert b"1/2/0" in old_picker[22 * 40:]

        preserved_flash = temp / "international-flash.bin"
        run_emulator(
            build / "p2000t-emulator", monitor, temp / "custom-seed.bin",
            650, True, auto_source=0, custom_server="http://terra:8080",
            flash=preserved_flash,
        )
        saved_custom = preserved_flash.read_bytes()
        run_emulator(
            build / "p2000t-emulator", monitor, temp / "preserved-custom.bin",
            650, True, auto_source=3, auto_channel=3, flash=preserved_flash,
            fixture=EMU / "tests" / "fixtures" / "petscii-100.txt",
        )
        assert preserved_flash.read_bytes() == saved_custom

        # An unavailable flash destination must keep the URL dialog open and
        # offer a retry, rather than fetching a page after an unreported loss.
        failed_save = run_emulator(
            build / "p2000t-emulator", monitor, temp / "failed-url-save.bin",
            650, True, auto_source=0, custom_server="http://terra:8080",
            flash=temp / "missing-directory" / "flash.bin",
        )
        assert b"Opslaan mislukt" in failed_save
        assert b"Probeer opnieuw" in failed_save
        assert b"Basisadres" in failed_save

        before = run_emulator(
            build / "p2000t-emulator", monitor, temp / "before.bin", 30, False
        )
        assert before == layout("OPENING")

        # Radio and emulator timing affect the lifetime of transient screens.
        for name, frames in [("SCAN", range(10, 25)), ("SAVE", range(25, 45))]:
            for frame in frames:
                shown = run_emulator(build / "p2000t-emulator", monitor,
                                     temp / (name+".bin"), frame, True)
                if shown == layout(name):
                    break
            else:
                raise AssertionError(f"Missed {name} screen")

        source_menu = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "source-menu.bin",
            100,
            True,
        )
        assert b"Kies een bron" in source_menu
        assert b"1  \x07NOS Teletekst" in source_menu
        assert b"2  \x07Teletekstarchief.nl" in source_menu
        assert b"3  \x07Internationale zenders" in source_menu
        assert b"0  \x07Eigen server" in source_menu
        assert b"Autostart na 60 s\x03Uit" in source_menu
        assert b"P2000T Teletekst" not in source_menu
        assert b"4  \x07" not in source_menu
        assert b"1/2/3/0" in source_menu

        for action in ("STOP,4", "STOP,0,STOP"):
            screen = run_emulator(build / "p2000t-emulator", monitor,
                                  temp / "menu-return.bin", 500, True, auto_keys=action)
            assert screen == source_menu
        picker = run_emulator(build / "p2000t-emulator", monitor,
                              temp / "catalogue.bin", 500, True, auto_keys="STOP,3,N")
        assert b"PetsciiProxy.nl" in picker and b"Lijst 2/4" in picker
        assert b"HR-TEXT" in picker and b"STOP\x07Terug" in picker
        for keys, label, commands in [
            ("STOP,3", b"1-9", b"\x03N\x07Volgende  \x03STOP\x07Terug"),
            ("STOP,3,N,N,N", b"1-8", b"\x03P\x07Vorige  \x03STOP\x07Terug"),
        ]:
            edge = run_emulator(build / "p2000t-emulator", monitor,
                                temp / "edge.bin", 550, True, auto_keys=keys)
            assert label in edge[20*40:21*40]
            assert edge[22*40:23*40] == b"\x04\x1d" + commands.ljust(37) + b"\x1c"


        shifted_menu = run_emulator(
            build / "p2000t-emulator", monitor, temp / "shifted-menu.bin",
            650, True, auto_keys="STOP,LSHIFT,RSHIFT",
        )
        # The monitor status cell overlaps the top stroke above the logo's 2.
        assert shifted_menu[:14 * 40] == source_menu[:14 * 40]
        assert b"START/I INDEX" not in source_menu

        custom_sources = temp / "custom-sources.bin"
        custom_flash = temp / "custom-flash.bin"
        custom = run_emulator(
            build / "p2000t-emulator",
            philips,  # Exercise repeated URL characters through the keyboard matrix.
            temp / "custom.bin",
            650,
            True,
            sources=custom_sources,
            auto_source=0,
            custom_server="http://terra:8080",
            flash=custom_flash,
        )
        assert b"NOS Telet" in custom
        assert custom_sources.read_bytes() == bytes((2,))
        assert b"http://terra:8080" in custom_flash.read_bytes()

        restored_custom_sources = temp / "restored-custom-sources.bin"
        restored_custom = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "restored-custom.bin",
            500,
            True,
            sources=restored_custom_sources,
            auto_source=0,
            flash=custom_flash,
        )
        assert b"NOS Telet" in restored_custom
        assert restored_custom_sources.read_bytes() == bytes((2,))

        sources = temp / "sources.bin"
        after = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "after.bin",
            500,
            True,
            sources=sources,
        )
        assert b"NOS Telet" in after
        assert b"Meer bevoegdheden" in after
        assert sources.read_bytes() == bytes((0,))
        assert b"za 05.sep 12:" in after[:40]

        old_archive_sources = temp / "old-archive-sources.bin"
        old_archive = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "old-archive.bin",
            500,
            True,
            protocol_version=6,
            sources=old_archive_sources,
            auto_source=2,
        )
        assert old_archive_sources.read_bytes() == b""
        assert b"P2WP/7" in old_archive
        assert b"1/0" in old_archive[22 * 40:]

        archive_sources = temp / "archive-sources.bin"
        archive = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "archive.bin",
            500,
            True,
            protocol_version=7,
            sources=archive_sources,
            auto_source=2,
        )
        assert archive_sources.read_bytes() == bytes((3,))
        assert b"NOS Telet" in archive

        settings_flash = temp / "settings-flash.bin"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "settings.bin",
            500,
            True,
            flash=settings_flash,
            auto_source_cycles=1,
        )
        assert settings_flash.read_bytes()[8:11] == bytes((0xFE, 1, 0))

        timed_sources = temp / "timed-sources.bin"
        timed = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "timed.bin",
            3400,
            True,
            flash=settings_flash,
            wait_opening=True,
            sources=timed_sources,
        )
        assert b"NOS Telet" in timed
        assert timed_sources.read_bytes()[0] == 0
        assert timed[35] == ord("V")

        # A saved 2 from an older ROM must never start any provider.
        legacy_data = bytearray(settings_flash.read_bytes())
        legacy_data[9] = 2
        settings_flash.write_bytes(legacy_data)
        legacy_menu = run_emulator(
            build / "p2000t-emulator", monitor, temp / "retired.bin", 3300, True,
            flash=settings_flash, wait_opening=True, sources=timed_sources,
        )
        assert timed_sources.read_bytes() == b""
        assert b"Autostart na 60 s\x03Uit" in legacy_menu
        for cycles, expected in [(2, 3), (3, 0), (4, 255)]:
            path = temp / f"settings-{cycles}.bin"
            run_emulator(build / "p2000t-emulator", monitor, temp / "cycle.bin",
                         400, True, flash=path, auto_source_cycles=cycles)
            assert path.read_bytes()[9] == expected
        # The saved Archive setting is still 3 even though its menu key is now 2.
        run_emulator(
            build / "p2000t-emulator", monitor, temp / "timed-archive.bin",
            3300, True, flash=temp / "settings-2.bin", wait_opening=True,
            sources=timed_sources,
        )
        assert timed_sources.read_bytes() == bytes((3,))

        viewer_pages = temp / "viewer-pages.txt"
        viewer = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "viewer.bin",
            1400,
            True,
            pages=viewer_pages,
            auto_keys="KP1,KP0,BACKSPACE,KP0,KP1,START,STOP",
        )
        assert viewer_pages.read_text().splitlines()[:3] == ["100", "101", "100"]
        assert b"Kies een bron" in viewer
        assert b"H\x07Hulp" in viewer

        metadata_pages = temp / "metadata-pages.txt"
        metadata_viewer = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "metadata-viewer.bin",
            650,
            True,
            pages=metadata_pages,
            auto_keys="RIGHT,START,STOP",
        )
        assert metadata_pages.read_text().splitlines()[:3] == ["100", "101", "100"]
        assert b"Kies een bron" in metadata_viewer

        fetching = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "fetching.bin",
            380,
            True,
            auto_keys="RIGHT", stall_fetch_after=1,
        )
        assert fetching[0] == 0x17
        assert fetching[2:4] == bytes((0x19, 0x07))
        assert b"NOS Telet" in fetching
        assert b"PAGINA WORDT OPGEHAALD" not in fetching

        graphics_page = bytearray(b" " * 960)
        graphics_page[:40] = bytes((0x17,)) + bytes((0x70,)) * 39
        graphics_page[80:90] = b"NOS Telet "
        graphics_fixture = temp / "graphics-header.json"
        graphics_fixture.write_text(
            json.dumps(
                {
                    "nextPage": "101",
                    "nextSubPage": "",
                    "binaryDisplay": base64.b64encode(graphics_page).decode("ascii"),
                }
            )
        )
        graphics_fetching = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "graphics-fetching.bin",
            380,
            True,
            auto_keys="RIGHT",
            fixture=graphics_fixture,
            stall_fetch_after=1,
            clock_valid=False,
        )
        assert graphics_fetching[4:40] == b" " * 36, \
            ("graphics header leaked behind the fetch indicator: " +
             repr(graphics_fetching[:40]))

        rotating_fetches = temp / "rotating-fetches.bin"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "rotating.bin",
            1450,
            True,
            fetches=rotating_fetches,
        )
        assert rotating_fetches.read_bytes()[:3] == bytes((0, 2, 0))

        paused_fetches = temp / "paused-fetches.bin"
        paused = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "paused.bin",
            900,
            True,
            fetches=paused_fetches,
            pause_frame=350,
        )
        assert paused_fetches.read_bytes() == bytes((0,))
        assert paused[39] == ord("A")

        loop_off_fetches = temp / "loop-off-fetches.bin"
        loop_off = run_emulator(
            build / "p2000t-emulator", monitor, temp / "loop-off.bin",
            1450, True, fetches=loop_off_fetches, auto_keys="L",
        )
        assert loop_off_fetches.read_bytes() == bytes((0,))
        assert loop_off[39] == ord("A")

        loop_on_fetches = temp / "loop-on-fetches.bin"
        run_emulator(
            build / "p2000t-emulator", monitor, temp / "loop-on.bin",
            1450, True, fetches=loop_on_fetches, auto_keys="L,L",
        )
        assert loop_on_fetches.read_bytes()[:3] == bytes((0, 2, 0)), \
            "L did not resume looping back to the first subpage"

        resumed_fetches = temp / "resumed-fetches.bin"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "resumed.bin",
            1050,
            True,
            fetches=resumed_fetches,
            pause_frame=350,
            resume_frame=450,
        )
        assert resumed_fetches.read_bytes()[:2] == bytes((0, 2)), \
            "A did not resume automatic subpage progression"

        manual_fetches = temp / "manual-fetches.bin"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "manual.bin",
            650,
            True,
            fetches=manual_fetches,
            auto_keys="S,KP2,ENTER,STOP",
        )
        assert manual_fetches.read_bytes()[:2] == bytes((0, 2))

        stepped_fetches = temp / "stepped-fetches.bin"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "stepped.bin",
            700,
            True,
            fetches=stepped_fetches,
            auto_keys=">,<,STOP",
        )
        stepped_subpages = stepped_fetches.read_bytes()
        assert stepped_subpages[:3] == bytes((0, 2, 1)), stepped_subpages

        zoom_removed = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "zoom-removed.bin",
            650,
            True,
            auto_keys="Z",
        )
        assert zoom_removed[0] != 0x0D
        assert b"NOS Telet" in zoom_removed

        shifted = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "shifted.bin",
            650,
            True,
            auto_keys="LSHIFT,RSHIFT",
        )
        assert b"12:34:" in shifted[:40]
        assert b"NOS Telet" in shifted

        help_page = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "help.bin",
            650,
            True,
            auto_keys="H",
        )
        expected_help = layout("HELP")
        assert b"Toetsen" in expected_help and b"Subpagina" in expected_help
        assert b"\x06[ P  /  ] N" in expected_help
        assert help_page == expected_help

        info_page = run_emulator(
            build / "p2000t-emulator", monitor, temp / "info.bin",
            650, True, auto_keys="H,2",
        )
        assert b"INFO 2/2" in info_page
        assert b"Z88DK 2.4 / SDCC - Z80" in info_page
        assert b"github.com/ifilot/" in info_page
        assert b"p2000t-teletekst-cartridge" in info_page
        assert b"CET" in info_page or b"CEST" in info_page
        for row in (1, 22):
            assert info_page[row*40:(row+1)*40] == layout("INFO")[row*40:(row+1)*40]
        help_back = run_emulator(
            build / "p2000t-emulator", monitor, temp / "help-back.bin",
            650, True, auto_keys="H,2,1",
        )
        assert help_back == expected_help

        help_pages = temp / "help-pages.txt"
        restored = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "help-restored.bin",
            750,
            True,
            pages=help_pages,
            auto_keys="H,ENTER,STOP",
        )
        assert help_pages.read_text().splitlines() == ["100"]
        assert b"Kies een bron" in restored

        reveal_page = bytearray(b" " * 960)
        reveal_page[80:90] = b"NOS Telet "
        reveal_page[40:54] = bytes((0x07,)) + b"PUBLIC" + bytes((0x18,)) + b"SECRET"
        reveal_fixture = temp / "reveal.json"
        reveal_fixture.write_text(
            json.dumps(
                {
                    "nextSubPage": "",
                    "binaryDisplay": base64.b64encode(reveal_page).decode("ascii"),
                }
            )
        )
        revealed = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "revealed.bin",
            650,
            True,
            auto_keys="?",
            fixture=reveal_fixture,
        )
        assert revealed[47] == 0x07
        assert revealed[48:54] == b"SECRET"

        rotating_reveal_fixture = temp / "rotating-reveal.json"
        rotating_reveal_fixture.write_text(
            json.dumps(
                {
                    "prevPage": "",
                    "nextPage": "101",
                    "nextSubPage": "100-1",
                    "binaryDisplay": base64.b64encode(reveal_page).decode("ascii"),
                }
            )
        )
        rotating_reveal_fetches = temp / "rotating-reveal-fetches.bin"
        rotating_revealed = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "rotating-revealed.bin",
            1350,
            True,
            fetches=rotating_reveal_fetches,
            auto_keys="?",
            fixture=rotating_reveal_fixture,
        )
        assert rotating_reveal_fetches.read_bytes()[:3] == bytes((0, 1, 0))
        assert rotating_revealed[47] == 0x07
        assert rotating_revealed[48:54] == b"SECRET"

        reconcealed = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "reconcealed.bin",
            675,
            True,
            auto_keys="?,?",
            fixture=reveal_fixture,
        )
        assert reconcealed[47] == 0x18
        assert reconcealed[48:54] == b"SECRET"

        auto_pages = temp / "auto-pages.txt"
        automatic = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "automatic.bin",
            1900,
            True,
            pages=auto_pages,
            auto_keys="V",
            repeat_fixture_subpage=True,
        )
        assert auto_pages.read_text().splitlines()[:3] == ["100", "100", "101"]
        assert automatic[35] == ord("V")

        for pause_key in ("A", "L"):
            held_pages = temp / f"held-{pause_key}-pages.txt"
            held_fetches = temp / f"held-{pause_key}-fetches.bin"
            held = run_emulator(
                build / "p2000t-emulator", monitor,
                temp / f"held-{pause_key}.bin", 1900, True,
                pages=held_pages, fetches=held_fetches,
                auto_keys=f"V,{pause_key}", repeat_fixture_subpage=True,
            )
            assert held_pages.read_text().splitlines() == ["100"], \
                f"{pause_key} let autorun replace the held page"
            assert held_fetches.read_bytes() == bytes((0,))
            assert held[35] == ord("V")  # Autorun remains selected but held.
            assert held[39] == ord("A")

        resumed_auto_pages = temp / "resumed-auto-pages.txt"
        run_emulator(
            build / "p2000t-emulator", monitor, temp / "resumed-auto.bin",
            1900, True, pages=resumed_auto_pages, auto_keys="V,L,L",
            repeat_fixture_subpage=True,
        )
        assert resumed_auto_pages.read_text().splitlines()[:3] == [
            "100", "100", "101",
        ]

        auto_skip_pages = temp / "auto-skip-pages.txt"
        run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "auto-skip.bin",
            1900,
            True,
            pages=auto_skip_pages,
            auto_keys="V",
            fail_page=101,
            fail_error=7,
        )
        assert auto_skip_pages.read_text().splitlines()[:4] == [
            "100", "100", "101", "102"
        ]

        timeout = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "timeout.bin",
            450,
            True,
            auto_keys="KP1,KP0,KP1",
            fail_page=101,
            fail_error=12,
        )
        assert b"Foutcode 0C" in timeout
        assert b"Server reageert niet" in timeout
        assert b"HTTP 000   LWIP 00   NET 00" in timeout

        for code, title in [(1, b"Geen verbinding"), (5, b"Serverfout")]:
            problem = run_emulator(
                build / "p2000t-emulator", monitor, temp / "problem.bin",
                450, True, auto_keys="KP1,KP0,KP1", fail_page=101, fail_error=code,
            )
            assert title in problem and f"Foutcode {code:02X}".encode() in problem

        not_found_input = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "not-found-input.bin",
            650,
            True,
            auto_keys="KP1,KP0,KP1,KP2",
            fail_page=101,
            fail_error=8,
        )
        assert not_found_input[36] == ord("2"), \
            "the not-found clock overwrote page-number entry"
        assert not_found_input[29] == ord(":")
        assert not_found_input[32] == ord(":")
        assert not_found_input[35] == ord(" "), \
            "the compact error-screen clock overlapped page-number entry"

        firmware_timeout = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "firmware-timeout.bin",
            3400,
            True,
            stall_fetch=True,
        )
        assert b"Foutcode 0C" in firmware_timeout
        assert b"Server reageert niet" in firmware_timeout

        fallback_timeout = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "fallback-timeout.bin",
            8000,
            True,
            stall_fetch=True,
            firmware_fetch_timeout=False,
        )
        assert b"Foutcode 81" in fallback_timeout
        assert b"STOP\x07Bronnen" in fallback_timeout
        assert fallback_timeout[40:80] == layout("ERROR")[40:80]
        assert b"Geen antwoord" in fallback_timeout

        wifi_return = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "wifi-return.bin",
            750,
            True,
            auto_keys="W,STOP",
        )
        assert b"Kies een bron" in wifi_return

        secured = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "secured.bin",
            500,
            True,
            wifi_security=1,
        )
        assert b"NOS Telet" in secured
        assert b"password" not in (temp / "secured.ram").read_bytes()
        unsupported = run_emulator(
            build / "p2000t-emulator", monitor, temp / "unsupported.bin",
            200, True, wifi_security=2,
        )
        assert b"Niet ondersteund" in unsupported
        assert b"Opnieuw zoeken" in unsupported and b"STOP" not in unsupported


        masked_entry = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "masked-entry.bin",
            51,
            True,
            wifi_security=1,
        )
        assert masked_entry[12 * 40 + 4] == ord("*") and b"Verborgen" in masked_entry

        visible_entry = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "visible-entry.bin",
            51,
            True,
            wifi_security=1,
            password_visible=True,
        )
        assert visible_entry[12 * 40 + 4] == ord("p") and b"Zichtbaar" in visible_entry

        legacy = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "legacy.bin",
            500,
            True,
            2,
        )
        assert b"NOS Telet" in legacy

        profile = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "profile.bin",
            100,
            True,
            saved_profile=True,
        )
        assert b"Kies een bron" in profile
        assert b"1  \x07NOS Teletekst" in profile

        incompatible = run_emulator(
            build / "p2000t-emulator",
            monitor,
            temp / "incompatible.bin",
            30,
            True,
            1,
        )
        assert b"Geen gedeelde P2WP-versie" in incompatible
