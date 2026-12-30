"""Greyscale screenshots of the cartridge for the manual, from the emulator.

    python3 render/schermen.py [screen ...]

Boots build/p2wp-cartridge.bin in emulator/build/p2000t-emulator (`make run`
builds both) and writes img/scherm-<screen>.png with a thin frame for the edge
of the screen. Teletext colours become greys. The menus are inverted, so that
they print as dark text on white.

"pagina" shows page 100 of NOS Teletekst as it is at that moment. It is only
made when named, because it needs the internet and its headlines change.
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

MANUAL = Path(__file__).resolve().parent.parent
REPO = MANUAL.parent
EMULATOR = REPO / "emulator"
OUTPUT = MANUAL / "img"
FIXTURE = ["--fixture", str(EMULATOR / "tests" / "fixtures" / "nos-100.json")]
SIZE = (720, 720)
BORDER = 6       # px of frame, at 720 px per screen width

# screen: (frame to stop at, emulator options, invert)
SCREENS = {
    "start": (30, FIXTURE, True),
    "wachtwoord": (80, FIXTURE + ["--auto", "--wifi-security", "1", "--wifi-password-visible"], True),
    "bronnen": (110, FIXTURE + ["--auto"], True),
    "pagina": (1500, ["--live", "--auto"], False),
}


def shoot(name):
    frame, options, invert = SCREENS[name]
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "screen.bgra"
        subprocess.run([str(EMULATOR / "build" / "p2000t-emulator"),
                        "--monitor", str(EMULATOR / "assets" / "P2000ROM.bin"),
                        "--cartridge", str(REPO / "build" / "p2wp-cartridge.bin"),
                        "--font", str(EMULATOR / "assets" / "Default.fnt"),
                        "--headless", "--frames", str(frame), "--dump-frame", str(raw), *options],
                       check=True, stderr=subprocess.DEVNULL)
        image = Image.frombytes("RGB", SIZE, raw.read_bytes(), "raw", "BGRX")
    grey = (ImageOps.invert(image) if invert else image).convert("L")
    margin = ImageOps.expand(grey, border=18, fill=255 if invert else 0)
    ImageOps.expand(margin, border=BORDER, fill=0).save(OUTPUT / f"scherm-{name}.png", optimize=True)
    print(f"wrote img/scherm-{name}.png")


def main():
    names = sys.argv[1:] or [name for name in SCREENS if name != "pagina"]
    unknown = set(names) - set(SCREENS)
    if unknown:
        raise SystemExit(f"Unknown screens: {', '.join(sorted(unknown))}")
    with ThreadPoolExecutor() as pool:
        list(pool.map(shoot, names))


if __name__ == "__main__":
    main()
