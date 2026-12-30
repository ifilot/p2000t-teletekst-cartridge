"""Prepare the board and shells of the cartridge without LEDs for render.py.

    python3 render/basis.py

The case project only holds the current cartridge, with LEDs. The one without
LEDs is the hardware of release v0.5.0, so this script takes it from git:

    pcb/p2000t-pico-web-interface.kicad_pcb  at v0.5.0, exported with kicad-cli
    enclosure/teletekst-top.stl              at v0.5.0, before the LED holes
    enclosure/teletekst-*.stl                rear shell and lettering

and writes to .render-work/manual/basis/ (not in git): board.glb,
mesh/meshes.json and the STLs. render.py runs it when those are missing.
KICAD_CLI overrides the KiCad 10 command line program.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
WORK = REPO / ".render-work" / "manual" / "basis"
CASE_DIR = Path(os.environ.get("P2000T_CASE_DIR",
                               "/mnt/d/PROGRAMMING/OpenSCAD/p2000t-cartridges-openscad"))
KICAD_CLI = os.environ.get("KICAD_CLI", "/mnt/c/Program Files/KiCad/10.0/bin/kicad-cli.exe")
REVISION = "v0.5.0"
BOARD = WORK / "board.kicad_pcb"
GLB = WORK / "board.glb"
MESHES = WORK / "mesh" / "meshes.json"
SHELLS = ("top", "bottom", "front-label", "top-label-01", "top-label-02")


def native(program, path):
    if str(program).lower().endswith(".exe"):
        return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()
    return str(path)


def from_git(path, target):
    target.write_bytes(subprocess.check_output(["git", "show", f"{REVISION}:{path}"], cwd=REPO))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    for name in SHELLS:
        from_git(f"enclosure/teletekst-{name}.stl", WORK / f"{name}.stl")
    from_git("pcb/p2000t-pico-web-interface.kicad_pcb", BOARD)
    subprocess.run([KICAD_CLI, "pcb", "export", "glb", "-f", "--include-tracks", "--include-pads",
                    "--include-silkscreen", "--include-soldermask",
                    "-o", native(KICAD_CLI, GLB), native(KICAD_CLI, BOARD)], check=True)
    shutil.rmtree(MESHES.parent, ignore_errors=True)
    subprocess.run([sys.executable, str(CASE_DIR / "scripts" / "glb2stl.py"), str(GLB),
                    str(MESHES.parent), "--seat", ""], check=True)


def ready():
    return GLB.is_file() and MESHES.is_file() and all((WORK / f"{n}.stl").is_file() for n in SHELLS)


if __name__ == "__main__":
    main()
