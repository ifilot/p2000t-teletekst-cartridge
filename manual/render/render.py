"""Render the monochrome line drawings of the manual in Blender.

    python3 render.py [view ...] [--samples N] [--px-per-mm N]

There are two variants of the cartridge, each with its own board and case:

    led     the current cartridge with two LEDs and a micro-USB opening. Needs
            the exports of the OpenSCAD case project (p2000t-cartridges-openscad,
            cartridge "teletekst"):
                cartridges/teletekst/stl/site/*.stl      scripts/build_site.py
                cartridges/teletekst/pcb/*.glb, mesh/    scripts/export_pcb.sh teletekst
    basis   the cartridge without LEDs, release v0.5.0. basis.py takes its board
            and shells from git and runs by itself when needed.

The plain shells of cartridges/multirom/stl/site/ are drawn as the SLOT 1
cartridge in the pictograms. Set P2000T_CASE_DIR to the case project (default
below) and BLENDER to override the Blender executable (by default the newest
Windows installation, else `blender`).

Writes, next to the manual sources:
    img/renders/<view>.png          greyscale line drawing on white
    img/renders/<view>-anchors.tex  TikZ coordinates of the callout anchors,
                                    in units of the image width and height
"""
import argparse
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import basis

HERE = Path(__file__).resolve().parent
MANUAL = HERE.parent
REPO = MANUAL.parent
WORK = REPO / ".render-work" / "manual"
OUTPUT = MANUAL / "img" / "renders"
CASE_DIR = basis.CASE_DIR
CARTRIDGE = CASE_DIR / "cartridges" / "teletekst"
SLOT1_CARTRIDGE = CASE_DIR / "cartridges" / "multirom"
PCB_ORIGIN = (61.59, 63.78)   # KiCad point at case X 0, Y 0 (teletekst/pcb.scad)
EDGE_REF = "J1"               # the edge connector


def site(stem):
    return CARTRIDGE / "stl" / "site" / f"p2000t-teletekst-{stem}.stl"


# case parts: (file, group, grey, toon shading, outlines)
VARIANTS = {
    "led": {
        "board": REPO / "pcb" / "p2000t-pico-web-interface.kicad_pcb",
        "glb": CARTRIDGE / "pcb" / "p2000t-pico-web-interface.glb",
        "meshes": CARTRIDGE / "pcb" / "mesh" / "meshes.json",
        "seat": ["D1", "D2"],     # as scripts/export_pcb.sh does (glb2stl.py --seat)
        "print_stl": False,
        "parts": [
            (site("top_main"), "top", 1.0, True, True),
            (site("top_label_teletekst"), "top", 0.30, False, False),
            (site("top_label_cartridge"), "top", 0.55, False, False),
            (site("top_namelabel"), "top", 0.30, False, False),
            (site("bottom_main"), "bottom", 1.0, True, True),
            (site("bottom_namelabel"), "bottom", 0.30, False, False),
        ],
    },
    "basis": {
        "board": basis.BOARD,
        "glb": basis.GLB,
        "meshes": basis.MESHES,
        "seat": [],
        "print_stl": True,        # enclosure/ frame, with mouse ears: see scene.py
        "parts": [
            (basis.WORK / "top.stl", "top", 1.0, True, True),
            (basis.WORK / "front-label.stl", "top", 0.30, False, False),
            (basis.WORK / "top-label-01.stl", "top", 0.30, False, False),
            (basis.WORK / "bottom.stl", "bottom", 1.0, True, True),
            (basis.WORK / "top-label-02.stl", "bottom", 0.30, False, False),
        ],
    },
}

# the plain shells of the MULTIROM case: a SLOT 1 cartridge in the pictograms
SLOT1_PARTS = ["top_main", "bottom_main"]


# --------------------------------------------------------------------------
# Greys: (grey, toon shading) of a GLB material, from its colour and role in
# meshes.json. 1.0 is white. Black parts (ICs, plastic) are a mid grey, so that
# they stand out but their outlines stay visible.
# --------------------------------------------------------------------------
def pcb_grey(mesh):
    if mesh["role"] == "copper":
        return 0.82, False          # edge connector fingers only
    if mesh["role"] == "silk":
        return 0.45, False
    if mesh["role"] == "board":
        return 1.0, True
    if mesh["role"] == "led":
        return 0.80, True
    if mesh["metal"]:
        return 0.93, True           # leads, shields, the USB port
    r, g, b = mesh["color"]
    light = 0.3 * r + 0.59 * g + 0.11 * b
    if light < 0.2:
        return 0.50, True           # black plastic
    if g > 0.45 and r < 0.1:
        return 0.86, True           # the green board and LED of the Pico
    return 0.62 + 0.35 * light, True


# --------------------------------------------------------------------------
# Views, in Blender coordinates: the top shell (LEDs, labels) faces +Z, the
# edge connector points to +Y and the wall with the USB opening is +X.
# print_mm is the width the picture is printed at: it sets the resolution and
# line widths.
# --------------------------------------------------------------------------
TOP = (0.0, 0.0, 1.0)
BOTTOM = (0.0, 0.0, -1.0)
CONNECTOR_DOWN = (0.0, -1.0, 0.0)
SHELL = ["top", "pcb", "bottom"]
FRONT_CORNER = (0.75, 1.0, 0.95)    # front face, connector end and the USB wall
BACK_CORNER = (0.62, -0.42, -1.0)   # rear face, label end and the USB wall

# case frame (teletekst/case.scad)
LEDS_CASE = (-32.95, 42.585, -1.0)
USB_CASE = {"led": (47.0, 32.86, 11.3),     # opening in the +X wall
            "basis": (47.0, 35.0, 11.0)}
USB_PORT_YZ = (32.86, 11.3)         # the port of the Pico, 20 mm behind it
BOOTSEL_CASE = (13.39, 37.58, 20.0)     # hole in the rear shell
BUTTON_CASE = (13.39, 37.58, 12.6)      # the button below it
PICO_LED_CASE = (20.59, 39.78, 20.0)
EDGE_CASE = (0.0, -47.0, 9.0)
EDGE_END_CASE = (0.0, -55.0, 9.0)
SCREW_CASE = (-40.0, 20.0, 19.0)
LABEL_CASE = {"led": (-6.0, 24.0, 0.0), "basis": (-2.0, 21.0, 0.0)}

PCB_PARTS = ["U1", "U2", "U3", "U5", "U6", "U7", "U8", "U9"]
LED_PARTS = ["D1", "D2", "R1", "R2"]


def case_anchors(variant, *names):
    known = {"leds": {"case": LEDS_CASE},
             "usb": {"case": USB_CASE[variant], "group": "bottom"},
             "bootsel": {"case": BOOTSEL_CASE, "group": "bottom"},
             "picoled": {"case": PICO_LED_CASE, "group": "bottom"},
             "screw": {"case": SCREW_CASE, "group": "bottom"},
             "front": {"case": LABEL_CASE[variant]},
             "edge": {"case": EDGE_CASE, "group": "pcb"},
             "edge_end": {"case": EDGE_END_CASE, "group": "bottom"}}
    return {name: known[name] for name in names if name != "leds" or variant == "led"}


def cartridge_views(variant):
    """The cartridge and its board: every view exists for both variants."""
    return [
        {   # title page: the closed cartridge, large
            "name": "omslag", "groups": SHELL, "direction": FRONT_CORNER, "up": TOP,
            "print_mm": 160, "outline_mm": 0.35, "detail_mm": 0.16},
        {   # the closed cartridge
            "name": "cartridge", "groups": SHELL, "direction": FRONT_CORNER, "up": TOP,
            "print_mm": 85, "anchors": case_anchors(variant, "leds", "usb", "edge", "front")},
        {   "name": "voorkant", "groups": SHELL, "direction": TOP, "up": CONNECTOR_DOWN,
            "print_mm": 46, "anchors": case_anchors(variant, "leds", "front", "edge_end")},
        {   "name": "achterkant", "groups": SHELL, "direction": BOTTOM, "up": CONNECTOR_DOWN,
            "print_mm": 46,
            "anchors": case_anchors(variant, "bootsel", "picoled", "screw", "edge_end")},
        {   # the USB wall, a hair off square: Freestyle takes minutes on edge-on faces
            "name": "zijkant", "groups": SHELL, "direction": (1, 0.004, 0.012), "up": TOP,
            "print_mm": 85, "anchors": case_anchors(variant, "usb")},
        {   # component side of the board (KiCad B side), seen straight on
            "name": "pcb-componentzijde", "groups": ["pcb"], "direction": BOTTOM,
            "up": CONNECTOR_DOWN, "print_mm": 88,
            "anchors": {**{ref: {"ref": ref} for ref in PCB_PARTS},
                        "A1": {"case": (-5.0, 34.0, 12.0), "group": "pcb"},
                        "port": {"case": (25.0, 32.86, 12.7), "group": "pcb"},
                        "button": {"case": BUTTON_CASE, "group": "pcb"},
                        "J1": {"case": EDGE_CASE, "group": "pcb"}}},
    ]


# --------------------------------------------------------------------------
# Pictograms: the cartridge with the props of props.py. Blender units are mm;
# the P2000T stands at the origin with its front to -Y. The props "usb", "pen"
# and "screws" are placed in the case frame of the cartridge, moved by "at".
# --------------------------------------------------------------------------
IN_SLOT2 = {"slot": 2, "lift": 0}       # square to the deck, front label to the front
ABOVE_SLOT2 = {"slot": 2, "lift": 150}
IN_SLOT1 = {"slot": 1, "lift": 0}
COMPUTER_VIEW = (-0.62, -1.0, 0.85)
PICTO_LINES = {"outline_mm": 0.2, "detail_mm": 0.09, "margin": 0.04}
COMPUTER = SHELL + ["computer", "slot1cart"]


def pictograms(variant):
    """The pictograms that show the cartridge: also for both variants."""
    return [
        {   # both cartridges in the P2000T
            "name": "picto-p2000t", "groups": COMPUTER,
            "cartridge": IN_SLOT2, "slot1cart": IN_SLOT1,
            "direction": COMPUTER_VIEW, "up": TOP, "print_mm": 40, **PICTO_LINES,
            "anchors": {"slot2": {"prop": "slot2_top"}, "slot1": {"prop": "slot1_top"}}},
        {   # the cartridge above SLOT 2: insert or remove
            "name": "picto-insteken", "groups": COMPUTER,
            "cartridge": ABOVE_SLOT2, "slot1cart": IN_SLOT1,
            "direction": COMPUTER_VIEW, "up": TOP, "print_mm": 40, **PICTO_LINES,
            "anchors": {"cart": {"case": (0.0, -55.0, 10.0), "group": "bottom"},
                        "slot": {"prop": "slot2_top"}}},
        {   # BOOTSEL through the hole while the cable goes in through the wall
            "name": "bootsel", "groups": SHELL + ["usb", "pen"],
            "usb": [47.0 + 14.0, *USB_PORT_YZ],
            "pen": [BOOTSEL_CASE[0], BOOTSEL_CASE[1], 27.0],
            "direction": BACK_CORNER, "up": CONNECTOR_DOWN, "print_mm": 70,
            "anchors": {**case_anchors(variant, "usb", "bootsel"),
                        "plug": {"case": (47.0 + 13.0, *USB_PORT_YZ), "group": "bottom"},
                        "pen": {"case": (*BOOTSEL_CASE[:2], 44.0), "group": "bottom"}}},
    ]


VIEWS = [{**view, "name": f"{view['name']}-{variant}", "variant": variant}
         for variant in VARIANTS for view in cartridge_views(variant) + pictograms(variant)]
VIEWS += [
    {   # LED side of the board (KiCad F side); without LEDs it is empty
        "name": "pcb-voorzijde-led", "variant": "led",
        "groups": ["pcb"], "direction": TOP, "up": CONNECTOR_DOWN, "print_mm": 46,
        "anchors": {ref: {"ref": ref} for ref in LED_PARTS}},
    {   # the router
        "name": "picto-router", "variant": "led", "groups": ["router"],
        "direction": (-0.35, -1.0, 0.5), "up": TOP, "print_mm": 40, **PICTO_LINES},
    {   # the television with a teletext page
        "name": "picto-scherm", "variant": "led", "groups": ["monitor"],
        "direction": (-0.35, -1.0, 0.22), "up": TOP, "print_mm": 40, **PICTO_LINES},
]


def program():
    if "BLENDER" in os.environ:
        return os.environ["BLENDER"]
    windows = sorted(Path("/mnt/c/Program Files").glob("Blender Foundation/Blender*/blender.exe"))
    return str(windows[-1]) if windows else shutil.which("blender") or "blender"


def native(blender, path):
    if str(blender).lower().endswith(".exe"):
        return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()
    return str(path)


def require(path):
    if not path.is_file():
        raise SystemExit(f"Missing {path}: see the docstring of {Path(__file__).name}")
    return path


# --------------------------------------------------------------------------
# a minimal reader for the S-expressions of a .kicad_pcb
# --------------------------------------------------------------------------
TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse_sexpr(text):
    stack, current = [], []
    for token in TOKEN.findall(text):
        if token == "(":
            stack.append(current)
            current = []
        elif token == ")":
            done, current = current, stack.pop()
            current.append(done)
        else:
            current.append(token[1:-1] if token.startswith('"') else token)
    return current[0]


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def child(node, name):
    found = children(node, name)
    return found[0] if found else None


def reference(fp):
    for prop in children(fp, "property"):
        if prop[1] == "Reference":
            return prop[2]
    text = child(fp, "fp_text")   # KiCad 6
    return text[2] if text and text[1] == "reference" else None


def finger_pads(board_file):
    """Rectangles [xmin, xmax, ymin, ymax] of the edge connector pads, in the
    case frame: the only copper the drawings show."""
    board = parse_sexpr(board_file.read_text(encoding="utf-8"))
    for fp in children(board, "footprint"):
        if reference(fp) != EDGE_REF:
            continue
        fx, fy = map(float, child(fp, "at")[1:3])
        rects = []
        for pad in children(fp, "pad"):
            at, size = child(pad, "at"), child(pad, "size")
            px, py = map(float, at[1:3])
            w, h = map(float, size[1:3])
            if len(at) > 3 and round(float(at[3])) % 180 == 90:
                w, h = h, w
            x0, y0 = PCB_ORIGIN[0] - (fx + px), PCB_ORIGIN[1] - (fy + py)
            rects.append([x0 - w / 2, x0 + w / 2, y0 - h / 2, y0 + h / 2])
        return rects
    raise SystemExit(f"{board_file.name}: no {EDGE_REF}")


def font_copy():
    """Noto Sans ExtraBold from TeX Live, copied where Windows Blender can read it."""
    source = Path(subprocess.check_output(["kpsewhich", "NotoSans-ExtraBold.ttf"], text=True).strip())
    target = WORK / source.name
    shutil.copyfile(source, target)
    return target


def config(blender, args, variant, views, font):
    spec = VARIANTS[variant]
    meshes = json.loads(require(spec["meshes"]).read_text())
    # an LED gets meshes of its own: mat_0_D1 is GLB material mat_0
    materials = {"_".join(Path(m["file"]).stem.split("_")[:2]): m
                 for m in sorted(meshes, key=lambda m: m["role"] == "led")}
    echo = require(CARTRIDGE / "stl" / "site" / "site.echo").read_text()
    pcb_matrix = json.loads(echo[echo.index("SITE") + 4:].rstrip().rstrip('"'))[0]
    return {
        "glb": native(blender, require(spec["glb"])),
        "pcb_matrix": pcb_matrix,
        "pcb_roles": {name: mesh["role"] for name, mesh in materials.items()},
        "pcb_greys": {name: pcb_grey(mesh) for name, mesh in materials.items()},
        "finger_pads": finger_pads(require(spec["board"])),
        "print_stl": spec["print_stl"],
        "case_parts": [
            {"path": native(blender, require(path)), "group": group, "grey": grey,
             "shade": shade, "lines": lines}
            for path, group, grey, shade, lines in spec["parts"]],
        "slot1_parts": [
            {"path": native(blender, require(SLOT1_CARTRIDGE / "stl" / "site" /
                                             f"p2000t-multirom-{stem}.stl")),
             "group": "slot1cart", "grey": 1.0}
            for stem in SLOT1_PARTS],
        "seat": spec["seat"],
        "font": native(blender, font),
        "views": views,
        "samples": args.samples,
        "px_per_mm": args.px_per_mm,
        "outline_mm": 0.25,
        "detail_mm": 0.12,
        "out_dir": native(blender, WORK / "frames"),
    }


def anchors_tex(meta):
    lines = [f"% Generated by render/render.py from {meta['name']}.png: do not edit.",
             f"% Coordinates in units of the image width (x) and height (y), origin bottom left."]
    for name, (x, y) in sorted(meta["anchors"].items()):
        lines.append(f"\\coordinate ({name}) at ({x:.4f},{y:.4f});")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("views", nargs="*", help="views to render (default: all)")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--px-per-mm", type=float, default=20.0)
    args = parser.parse_args()
    unknown = set(args.views) - {v["name"] for v in VIEWS}
    if unknown:
        raise SystemExit(f"Unknown views: {', '.join(sorted(unknown))}")

    selected = [v for v in VIEWS if not args.views or v["name"] in args.views]
    if any(v["variant"] == "basis" for v in selected) and not basis.ready():
        basis.main()
    blender = program()
    (WORK / "frames").mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    font = font_copy()

    def render(variant):
        views = [v for v in selected if v["variant"] == variant]
        if not views:
            return
        cfg = WORK / f"config-{variant}.json"
        cfg.write_text(json.dumps(config(blender, args, variant, views, font), indent=1),
                       encoding="utf-8")
        subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1",
                        "--python", native(blender, HERE / "scene.py"), "--",
                        native(blender, cfg)], check=True)

    with ThreadPoolExecutor() as pool:      # one Blender per variant
        list(pool.map(render, VARIANTS))

    for view in selected:
        frame = WORK / "frames" / f"{view['name']}.png"
        with Image.open(frame) as rgba:
            white = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            white.alpha_composite(rgba.convert("RGBA"))
            white.convert("L").save(OUTPUT / f"{view['name']}.png", optimize=True,
                                    dpi=(args.px_per_mm * 25.4,) * 2)
        meta = json.loads((WORK / "frames" / f"{view['name']}.json").read_text())
        if meta["anchors"]:
            (OUTPUT / f"{view['name']}-anchors.tex").write_text(anchors_tex(meta), encoding="utf-8")
        print(f"wrote img/renders/{view['name']}.png", flush=True)


if __name__ == "__main__":
    main()
