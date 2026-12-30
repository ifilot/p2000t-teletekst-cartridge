# Handleidingen: Teletekst Cartridge

Dutch user manuals for the SLOT 2 Teletekst cartridge, written in LaTeX. The two variants are sold separately, so each has its own manual: the current cartridge **with two LEDs** and the earlier one **without LEDs** (release v0.5.0). Neither manual mentions the other variant. They use the same A4 two-column layout and monochrome line drawings as the manual of the SD-card cartridge in `p2000t-sdcard`.

## Building the PDFs

You need TeX Live with LuaLaTeX and `latexmk`. The Noto Sans fonts ship with TeX Live.

```sh
make            # or: latexmk
```

| Main document | PDF | `\uitvoering` | `\lettergrootte` |
| --- | --- | --- | --- |
| `handleiding-met-lampjes.tex` | `build/handleiding-met-lampjes.pdf` | `led` | 8.4pt |
| `handleiding-zonder-lampjes.tex` | `build/handleiding-zonder-lampjes.pdf` | `basis` | 9.6pt |

`\lettergrootte` is the body text size, set to the largest value that keeps the manual at 6 pages. Check the page count after changing the text.

The `build/` folder is not tracked by git.

Both share the text in `handleiding.tex` and `hoofdstukken/`. Text for one variant goes in `\metlampjes{...}` or `\zonderlampjes{...}`. Drawings that show the cartridge are included as `<name>-\uitvoering`.

## Layout

| Path | Contents |
| --- | --- |
| `handleiding.tex` | Shared body, not built directly; `\versie` is the manual version, `\firmware` the software version it describes |
| `hoofdstukken/` | One file per chapter |
| `stijl/handleiding.sty` | House style: page layout, headings, warning boxes, pictograms, LED and DIP-switch drawings, callouts |
| `img/renders/` | Blender line drawings (committed) and their callout anchors (`*-anchors.tex`, generated) |
| `img/scherm-*.png` | Greyscale screenshots from the emulator (generated) |
| `render/` | Scripts that produce `img/renders/` and `img/scherm-*.png` |

## Regenerating the drawings

```sh
make tekeningen                             # all views
python3 render/render.py picto-router       # a single view
```

`render/render.py` renders the views in Blender with `render/scene.py`, one Blender process per variant. View names ending in `-led` and `-basis` show the cartridge with and without LEDs.

- **With LEDs**: the board and enclosure exports of the OpenSCAD case project `p2000t-cartridges-openscad`, cartridge `teletekst`: `stl/site/*.stl` (from `scripts/build_site.py`) and `pcb/*.glb` with `pcb/mesh/meshes.json` (from `scripts/export_pcb.sh teletekst`).
- **Without LEDs**: `render/basis.py` takes the board and the enclosure of tag v0.5.0 from git, exports the board with KiCad 10 and stores the result in `.render-work/manual/basis/`. `render.py` runs it when that folder is empty. The mouse ears of the printable shells are cut off in `scene.py`.

The pictograms (`picto-*`, `bootsel-*`) add the props of `render/props.py`. The SLOT 1 cartridge in them is the plain shell of the case project's `multirom` cartridge.

| Variable | Default |
| --- | --- |
| `P2000T_CASE_DIR` | `/mnt/d/PROGRAMMING/OpenSCAD/p2000t-cartridges-openscad` |
| `BLENDER` | the newest Windows installation under `C:\Program Files\Blender Foundation`, else `blender` |
| `KICAD_CLI` | `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe` |

Each view writes `img/renders/<view>.png` and `img/renders/<view>-anchors.tex`, the TikZ coordinates of the parts the callouts point to. The callout text is set in LaTeX, so a re-render does not move a label away from its part.

## Regenerating the screenshots

```sh
make schermen
python3 render/schermen.py pagina           # NOS page 100, live from the internet
```

`render/schermen.py` runs `build/p2wp-cartridge.bin` in the emulator, so run `make run` in the repository root once first. `pagina` is only made when named, because its headlines change.

After a new release, run `make schermen` and update `\firmware` in `handleiding.tex`, the texts that quote screen messages (`\scherm{...}`) and the key table in `hoofdstukken/05-lezen.tex`.
