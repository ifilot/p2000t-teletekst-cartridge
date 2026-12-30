"""Props for the pictograms, built from simple solids in Blender: a stylised
Philips P2000T, a router, a television, a micro-USB plug and a pen. Imported
by scene.py.

All sizes in mm, Blender coordinates: +Z up, the front of each object faces -Y.

P2000T     x -200..200, y -170..170, z 0..85: a steep wedge. The cartridge
           housing stands upright on the sloping deck, on its left: SLOT 1 is the
           front pocket, SLOT 2 the one behind it (slot_matrix, slot_top).
router     x -75..75, y -50..50, with two antennas.
monitor    x -190..190, a television with a teletext page, screen to -Y.

In the case frame of the cartridge (scene.py):
usb        a micro-USB plug, its tip at the origin, pointing to -X.
pen        a pen, its tip at the origin, pointing to -Z.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

DARK = 0.58     # P2000T keyboard deck and housing (black in reality)
BASE = 0.45     # P2000T base under the beige shell
KEY = 1.0       # keys (beige in reality)

# P2000T side profile (y, z), from photos and a video of the machine: a steep
# wedge, thin at the front. The dark deck is a panel on top of the beige shell.
# Behind it the beige top cover: a flat, level block. Its top has a smooth strip
# and then louvers across the full width, which come out as slots in both end
# walls. The back face is vertical: a beige lip over a dark recess with the
# connectors, between beige legs.
FRONT = (-170.0, 14.0)             # front top edge of the shell
JUNCTION = (25.0, 76.0)            # back edge of the deck, front of the top cover:
                                   # the cover is some 42% of the depth (side view)
COVER_TOP = 81.0
LOUVERS = [97.0 + 8.5 * k for k in range(8)]    # y of the louver slots in the top
BACK_PANEL = (163.0, 8.0, 52.0)    # y of the recessed back panel, its z range
PLATE = 3.0                        # thickness of the dark deck panel
DECK_ANGLE = math.atan2(JUNCTION[1] - FRONT[1], JUNCTION[0] - FRONT[0])
DECK_LENGTH = math.hypot(JUNCTION[1] - FRONT[1], JUNCTION[0] - FRONT[0])
# cartridge housing: upright on the sloping deck, vertical walls and slots,
# a level top. Cartridges go in vertically.
HOUSING_Y = (JUNCTION[0] - 73.0, JUNCTION[0] - 1.0)
HOUSING_TOP = COVER_TOP + 4.0
SLOT1_Y = HOUSING_Y[0] + 22.0      # middle of the SLOT 1 pocket
SLOT_PITCH = 36.0                  # SLOT 2 lies this far behind SLOT 1
SLOT_DEPTH = 72.0                  # connector end below the rim: in the P2000T


def deck_u(y):
    """Distance along the deck from its front edge, at world y."""
    return (y - FRONT[0]) / math.cos(DECK_ANGLE)


def deck_z(y):
    """Height of the top of the deck panel at world y."""
    return FRONT[1] + PLATE / math.cos(DECK_ANGLE) + (y - FRONT[0]) * math.tan(DECK_ANGLE)


class Builder:
    """Makes meshes in one collection, painted with scene.py's materials."""

    def __init__(self, material, coll, nolines, parent, font):
        self.material, self.coll, self.nolines, self.parent = material, coll, nolines, parent
        self.font = font
        self.objects = []

    def _link(self, name, mesh, grey, shade, lines, matrix, bevel):
        obj = bpy.data.objects.new(name, mesh)
        (self.coll if lines else self.nolines).objects.link(obj)
        obj.parent = self.parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = matrix
        mesh.materials.append(self.material(grey, shade))
        if bevel:
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
        self.objects.append(obj)
        return obj

    def boxes(self, name, boxes, grey, shade=True, lines=True, matrix=None, bevel=0.0):
        """One mesh of axis-aligned boxes ((x0, x1), (y0, y1), (z0, z1))."""
        bm = bmesh.new()
        for (x0, x1), (y0, y1), (z0, z1) in boxes:
            geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
            bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=geom)
            bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=geom)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, grey, shade, lines, matrix or Matrix.Identity(4), bevel)

    def prism(self, name, profile, x0, x1, grey, shade=True, bevel=0.0, axis="x"):
        """Extrude a profile from x0 to x1: a (y, z) profile along X, or with
        axis 'y' an (x, z) profile along Y."""
        bm = bmesh.new()
        if axis == "x":
            ring0 = [bm.verts.new((x0, y, z)) for y, z in profile]
            ring1 = [bm.verts.new((x1, y, z)) for y, z in profile]
        else:
            ring0 = [bm.verts.new((x, x0, z)) for x, z in profile]
            ring1 = [bm.verts.new((x, x1, z)) for x, z in profile]
        bm.faces.new(list(reversed(ring0)))
        bm.faces.new(ring1)
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, grey, shade, True, Matrix.Identity(4), bevel)

    def turned(self, name, profile, grey, matrix=None, lines=True, sides=48):
        """Solid of revolution about +Z: a (radius, z) profile from bottom to top."""
        bm = bmesh.new()
        rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / sides),
                                r * math.sin(2 * math.pi * k / sides), z)) for k in range(sides)]
                 for r, z in profile]
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        for low, high in zip(rings, rings[1:]):
            for k in range(sides):
                j = (k + 1) % sides
                bm.faces.new((low[k], low[j], high[j], high[k])).smooth = True
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, grey, True, lines, matrix or Matrix.Identity(4), 0.0)

    def text(self, name, body, size, matrix, grey):
        curve = bpy.data.curves.new(name, "FONT")
        curve.body, curve.font, curve.size = body, self.font, size
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        curve.extrude = 0.2
        obj = bpy.data.objects.new(name, curve)
        self.nolines.objects.link(obj)
        obj.parent = self.parent
        obj.matrix_basis = matrix
        curve.materials.append(self.material(grey, False))
        self.objects.append(obj)
        return obj

    def subtract(self, obj, cutter_boxes, sharp=False):
        cutter = self.boxes(obj.name + "_cut", cutter_boxes, 1.0)
        self.objects.remove(cutter)
        cutter.hide_render = True
        cutter.display_type = "WIRE"
        mod = obj.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
        # the boolean first, then the bevel; sharp: no bevel on the cut
        if "bevel" in obj.modifiers and not sharp:
            obj.modifiers.move(len(obj.modifiers) - 1, 0)


def deck_matrix():
    """Frame on the deck panel: x across, u along the deck from its front edge,
    n normal to it (n 0 is the top of the panel)."""
    return (Matrix.Translation((0.0, FRONT[0], FRONT[1]))
            @ Matrix.Rotation(DECK_ANGLE, 4, "X") @ Matrix.Translation((0, 0, PLATE)))


def slot_y(slot):
    return SLOT1_Y + (slot - 1) * SLOT_PITCH


def slot_matrix(slot, lift=0.0):
    """Where a cartridge goes in SLOT 1 or 2, upright, front label to the front:
    maps the cartridge in Blender frame (top +Z, edge connector +Y)."""
    floor = HOUSING_TOP - SLOT_DEPTH
    return (Matrix.Translation((-100.0, slot_y(slot) - 10.0, floor + 55.0 + lift))
            @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X"))


def slot_top(slot):
    """Middle of the opening of a slot, world."""
    return Vector((-100.0, slot_y(slot), HOUSING_TOP))


def basis(origin, ex, ez):
    """Matrix with local x along ex and local z along ez (both unit, at right angles)."""
    ex, ez = Vector(ex).normalized(), Vector(ez).normalized()
    ey = ez.cross(ex)
    m = Matrix((ex, ey, ez)).transposed().to_4x4()
    m.translation = origin
    return m


def build_p2000t(b):
    b.boxes("base", [((-195, 195), (-166, 166), (0, 6))], BASE)
    # the beige shell: wedge under the deck, top cover behind it
    b.prism("shell", [(FRONT[0], 6), (JUNCTION[0], 6), JUNCTION, FRONT], -200, 200, 1.0)
    cover = b.boxes("cover", [((-200, 200), (JUNCTION[0], 170), (6, COVER_TOP))], 1.0)
    yp, z0, z1 = BACK_PANEL
    b.subtract(cover, [((-165, 165), (yp, 175), (z0, z1))])
    b.boxes("back_panel", [((-165, 165), (yp - 0.5, yp + 0.3), (z0, z1))], BASE)
    b.boxes("connectors", [((-130, -95), (yp, yp + 3), (18, 30)), ((-20, 30), (yp, yp + 3), (16, 25)),
                           ((80, 110), (yp, yp + 3), (18, 30))], DARK)
    # louvers: dark slots across the top, ending in slots in both end walls
    b.boxes("louvers", [((-197, 197), (y, y + 3), (COVER_TOP, COVER_TOP + 0.3)) for y in LOUVERS]
            + [((x0, x0 + 0.3), (y, y + 3), (COVER_TOP - 24, COVER_TOP - 3))
               for y in LOUVERS for x0 in (-200.3, 200.0)], 0.40, shade=False)
    b.boxes("power", [((128, 146), (128, 146), (COVER_TOP, COVER_TOP + 3))], DARK)

    deck = deck_matrix()
    b.boxes("panel", [((-199, 199), (1, DECK_LENGTH - 0.5), (-PLATE, 0))], DARK, matrix=deck)

    # cartridge housing, upright: SLOT 1 in front, SLOT 2 behind it
    y0, y1 = HOUSING_Y
    housing = b.boxes("housing", [((-165, -35), (y0, y1), (deck_z(y0) - 30, HOUSING_TOP))], DARK,
                      bevel=1.2)
    b.subtract(housing, [((-152, -48), (y - 12, y + 12), (HOUSING_TOP - 28, HOUSING_TOP + 5))
                         for y in (slot_y(1), slot_y(2))])
    b.text("label", "P2000T", 13,
           Matrix.Translation((-100, y0 - 0.3, (deck_z(y0) + HOUSING_TOP) / 2))
           @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.97)
    for number, y in (("1", slot_y(1)), ("2", slot_y(2))):
        b.text(f"slot{number}", number, 11, Matrix.Translation((-41.5, y, HOUSING_TOP + 0.1)),
               0.97)

    # cassette drive, on the deck beside the housing
    u0, u1 = deck_u(y0), deck_u(y1)
    b.boxes("cassette", [((-15, 180), (u0, u1), (0, 3))], DARK, matrix=deck)
    b.boxes("cassette_window", [((5, 165), (u0 + 5, u0 + 24), (3, 3.8))], 0.88, matrix=deck)
    b.boxes("cassette_door", [((95, 165), (u0 + 32, u1 - 6), (3, 4.5)),
                              ((30, 46), (u0 + 45, u0 + 57), (3, 7))], DARK, matrix=deck)
    # keyboard: four rows of fourteen, a row with the space bar, a numeric pad
    pitch, size, keys = 19.0, 15.0, []

    def key(col, row, width=1):
        x0 = -178 + col * pitch
        y0 = 12 + row * pitch
        keys.append(((x0, x0 + size + (width - 1) * pitch), (y0, y0 + size), (0, 6)))

    for row in range(1, 5):
        for col in range(14):
            key(col, row)
    key(0, 0), key(1, 0), key(3, 0, 8), key(12, 0), key(13, 0)
    for row in range(5):
        for col in range(3):
            x0 = 108 + col * pitch
            y0 = 12 + row * pitch
            keys.append(((x0, x0 + size), (y0, y0 + size), (0, 6)))
    b.boxes("keys", keys, KEY, matrix=deck, bevel=1.5)


def build_router(b):
    b.boxes("body", [((-75, 75), (-50, 50), (4, 30))], 1.0, bevel=5)
    b.boxes("feet", [((x - 8, x + 8), (y - 8, y + 8), (0, 5)) for x in (-55, 55) for y in (-35, 35)],
            DARK)
    b.boxes("lights", [((x, x + 6), (-50.4, -49.8), (15, 19)) for x in (-60, -46, -32, -18)], 0.35,
            shade=False)
    b.boxes("vents", [((-50, 50), (y, y + 3), (30, 30.3)) for y in (-20, -10, 0, 10, 20)], 0.55,
            shade=False)
    for x, lean in ((-55, -10), (55, 10)):
        hinge = Matrix.Translation((x, 50, 20)) @ Matrix.Rotation(math.radians(lean), 4, "Y")
        b.turned(f"antenna{x}", [(6, -8), (6, 12), (4.5, 16), (3.5, 118), (2, 121)], DARK, hinge)


def build_monitor(b):
    """A television: the front bezel, a tapered back and a teletext page."""
    b.prism("back", [(20, 30), (150, 70), (150, 250), (20, 290)], -170, 170, 0.92, bevel=4)
    shell = b.boxes("shell", [((-190, 190), (-30, 25), (12, 305))], 1.0, bevel=6)
    b.subtract(shell, [((-168, 118), (-40, -18), (42, 280))], sharp=True)
    b.boxes("feet", [((-150, -100), (-20, 60), (0, 14)), ((100, 150), (-20, 60), (0, 14))], DARK)
    b.boxes("knobs", [((138, 172), (-34, -30), (z, z + 14)) for z in (250, 226, 202)], DARK, bevel=1)
    b.boxes("speaker", [((136, 174), (-30.4, -30), (z, z + 4)) for z in range(48, 180, 10)], 0.55,
            shade=False)
    # the page: a header line, a title bar, and rows of text with page numbers
    b.boxes("page", [((-167, 117), (-18.2, -17.8), (43, 279))], 1.0, shade=False)
    b.boxes("header", [((20, 82), (-18.6, -18.2), (264, 271)), ((88, 108), (-18.6, -18.2), (264, 271))],
            0.55, shade=False)
    b.boxes("band", [((-158, 108), (-18.6, -18.2), (194, 256))], 0.35, shade=False)
    b.text("title", "TELETEKST", 41, Matrix.Translation((-25, -18.9, 225))
           @ Matrix.Rotation(math.pi / 2, 4, "X"), 1.0)
    rows = [(172, 150), (154, 190), (136, 168), (118, 140)]
    b.boxes("rows", [((-150, -150 + w), (-18.6, -18.2), (z, z + 8)) for z, w in rows], 0.45, shade=False)
    b.boxes("numbers", [((78, 104), (-18.6, -18.2), (z, z + 8)) for z, _ in rows], 0.35, shade=False)
    b.boxes("footer", [((-158, 108), (-18.6, -18.2), (56, 102))], 0.35, shade=False)
    b.boxes("footer_text", [((x, x + w), (-18.9, -18.6), (z, z + 7)) for x, w in ((-146, 95), (-14, 95))
                            for z in (82, 67)], 1.0, shade=False)


def build_usb(b):
    # 7 x 2 mm plug, 11 x 7.5 mm overmold: what the opening in the case fits
    b.boxes("plug", [((0, 7), (-3.5, 3.5), (-1.0, 1.0))], 0.93)
    b.boxes("overmold", [((6, 26), (-5.5, 5.5), (-3.7, 3.7))], DARK, bevel=1)
    b.turned("cable", [(2.6, 25), (2.0, 34), (2.0, 62)], DARK, Matrix.Rotation(math.pi / 2, 4, "Y"))


def build_pen(b):
    b.turned("tip", [(0.5, 0), (1.2, 4), (1.4, 8)], 0.93)
    b.turned("barrel", [(1.6, 8), (4.0, 22), (4.0, 62)], 1.0)
    b.turned("cap", [(4.0, 62), (3.6, 67)], DARK)

