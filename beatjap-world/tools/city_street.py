"""Generate two city streets and their offline plates. Run python -I from the worktree."""
import argparse
from functools import cache
from math import radians, tan
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_nbt import Template
from generate_templates import city_block, OUTPUT
from humor_v3_structures import Structure, preview_font
from arsenal_structures import VanillaPreview, DIRECTIONS, face_geometry

ROOT = Path(__file__).resolve().parents[2]
CLIENT = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PLATES = ROOT / "_preview/art-city-street"
BRICK = "bricks"
PLASTER = "white_terracotta"
STONE = "polished_andesite"
LIME = "smooth_sandstone"
BEAM = "dark_oak_planks"
TILE = "deepslate_tiles"
WOOD = "stripped_spruce_log"


def rotate(x, z, turns):
    for _ in range(turns):
        x, z = 31 - z, x
    return x, z


def street(height, *lots, pools=("blocks",) * 4):
    """Each lot faces south in the NW quadrant. Rotate the lots, never the street datum."""
    result = city_block(height, pools)
    for turns, lot in enumerate(lots):
        sides = {d: DIRECTIONS[(i + turns) % 4] for i, d in enumerate(DIRECTIONS)}
        axes = {"x": "z", "z": "x"} if turns % 2 else {}
        for (x, y, z), ((block, props), nbt) in lot._blocks.items():
            x, z = rotate(x, z, turns)
            state = {sides.get(k, k): sides.get(v, axes.get(v, v)) for k, v in props}
            result.block((x, y, z), block, properties=state, nbt=nbt)
    # Clear terrain inside the rooms and through the full width of both roads.
    for y in range(1, height):
        for z in range(32):
            for x in range(32):
                if (x, y, z) not in result._blocks:
                    result.block((x, y, z), "minecraft:air")
    return result


class Lot(Structure):
    def __init__(self):
        super().__init__((14, 15, 14))

    def post(self, x, z, low, high, block=WOOD):
        self.box((x, low, z), (x, high, z), block, **({"axis": "y"} if block.endswith("_log") else {}))

    def slab(self, x, y, z, material, half="bottom"):
        self.put(x, y, z, material + "_slab", type=half, waterlogged="false")

    def lamp(self, x, y, z, hanging=True):
        self.put(x, y, z, "lantern", hanging=str(hanging).lower(), waterlogged="false")

    def door(self, x, z, face="north", hinge="left", opened=False, wood="spruce"):
        for y, half in enumerate(("lower", "upper"), 1):
            self.put(x, y, z, wood + "_door", facing=face, half=half, hinge=hinge,
                     open=str(opened).lower(), powered="false")

    def window(self, x, z, y=2, height=1, side=False):
        for dy in range(height):
            self.pane(x, y + dy, z, *(("north", "south") if side else ("east", "west")))

    def room(self, x, z, X, Z, top, wall):
        self.box((x + 1, 0, z + 1), (X - 1, 0, Z - 1), "spruce_planks")
        self.shell((x, 1, z), (X, top, Z), wall)
        for i in (x, X):
            for j in (z, Z):
                self.post(i, j, 1, top)
        self.box((x, top, z), (X, top, Z), BEAM)

    def flight(self, x, z, floor):
        """Ascend north. Leave the landing at z-1 and two blocks above each tread."""
        for y in range(1, floor + 1):
            j = z + floor - y
            if y > 1:
                self.post(x, j, 1, y - 1, BEAM)
            self.stair(x, y, j, "spruce_stairs", "north")
            if y < floor <= y + 2:
                self.put(x, floor, j, "air")
        for j in range(z, z + 3):
            self.put(x + 1, floor + 1, j, "spruce_fence", north=str(j > z).lower(),
                     south=str(j < z + 2).lower(), east="false", west="false", waterlogged="false")

    def roof(self, x, X, z, Z, base, cross=False):
        """A shallow tile pitch with a thin overhanging verge and a separate ridge."""
        for i in range(x - 1, X + 2):
            for j in range(z - 1, Z + 2):
                a, b = (j, i) if cross else (i, j)
                depth = min(j - z + 1, Z + 1 - j)
                y = base + depth // 2
                if depth == 0:
                    self.slab(a, base, b, "deepslate_tile")
                elif depth * 2 == Z - z + 2:
                    self.put(a, y, b, TILE)
                    self.slab(a, y + 1, b, "polished_deepslate")
                elif depth % 2:
                    self.put(a, y, b, TILE)
                else:
                    self.slab(a, y, b, "deepslate_tile")
                if depth >= 2:
                    if i in (x, X):
                        self.post(a, b, base, y - 1, BRICK)
                    elif depth % 2 == 0:
                        self.slab(a, y - 1, b, "deepslate_tile", "top")

    def wash(self, x, X, z, y, cloth):
        self.box((x, y, z), (X, y, z), WOOD, axis="x")
        for i, color in cloth:
            self.put(i, y, z + 1, color + "_wall_banner", facing="south",
                     nbt={"id": "minecraft:banner"})

    def table(self, x, z, pot):
        self.stair(x - 1, 1, z, "spruce_stairs", "west")
        self.stair(x + 1, 1, z, "spruce_stairs", "east")
        self.slab(x, 1, z, "dark_oak", "top")
        self.put(x, 2, z, pot)


def bookshop():
    b = Lot()
    b.room(2, 2, 12, 12, 9, BRICK)
    b.box((2, 5, 2), (12, 5, 12), LIME)
    b.box((3, 5, 3), (11, 5, 11), "spruce_planks")
    b.box((3, 9, 3), (11, 9, 11), STONE)
    b.box((6, 9, 5), (8, 9, 7), "glass")
    # Pair the windows around the corner, with a raised parapet over the entrance.
    for i in range(2, 13):
        for x, z in ((i, 2), (2, i), (i, 12), (12, i)):
            if i in (2, 12):
                b.post(x, z, 1, 8, BRICK)
            b.put(x, 4, z, BEAM)
            b.put(x, 9, z, LIME)
            b.put(x, 10, z, BRICK)
            b.slab(x, 11, z, "smooth_sandstone")
            if i in (3, 4, 6, 7, 10, 11):
                b.window(x, z, 6, 2, x != i)
                b.window(x, z, 2, 2, x != i)
            if i in (3, 4, 6, 7):
                b.put(x, 1, z, STONE)
        for side in (False, True):
            x, z = (12, i) if side else (i, 12)
            u, v = (13, i) if side else (i, 13)
            face = "west" if side else "north"
            if i in (2, 5, 8):
                b.post(x, z, 1, 3, WOOD)
            if i in (2, 5, 9, 12):
                b.put(x, 8, z, LIME)
            b.slab(u, 9, v, "smooth_sandstone")
            if i < 9:
                b.stair(u, 4, v, ("birch" if i % 2 else "mangrove") + "_stairs", face)
            else:
                b.slab(u, 4, v, "dark_oak", "top")
                b.put(x, 4, z, "mangrove_planks")
                b.put(x, 11, z, LIME)
                b.slab(x, 12, z, "smooth_sandstone")
            if i in (10, 11):
                b.put(x, 11, z, "cut_sandstone")
    b.slab(13, 9, 13, "smooth_sandstone")
    b.slab(13, 4, 13, "dark_oak", "top")
    b.put(12, 10, 12, "chiseled_sandstone")
    # Recessed porch. The open door leaves fold against the two jambs.
    b.box((9, 1, 9), (12, 3, 12), "air")
    b.box((9, 0, 9), (12, 0, 12), STONE)
    b.box((9, 4, 9), (11, 4, 11), BEAM)
    for x, z in ((9, 9), (12, 9), (9, 12)):
        b.post(x, z, 1, 3, "stripped_mangrove_log")
    for x in (10, 11):
        b.door(x, 9, "north", "left" if x == 10 else "right", True, "dark_oak")
        b.window(x, 9, 3)
        b.window(9, x, 1, 3, True)
    b.box((10, 1, 10), (11, 1, 12), "red_carpet")
    for x, z in ((12, 10), (10, 12), (5, 13), (13, 5)):
        b.lamp(x, 3, z)
    for x, z in ((3, 13), (4, 13), (13, 6), (13, 7)):
        b.slab(x, 5, z, "dark_oak", "top")
        b.put(x, 6, z, "potted_poppy" if x + z in (16, 19) else "potted_azalea_bush")
    # Back shelving, sales counter, reading bench, stair and upper living space.
    b.flight(3, 4, 5)
    b.box((5, 1, 3), (10, 3, 3), "bookshelf")
    for x in (5, 10):
        b.post(x, 3, 1, 3)
    b.box((5, 4, 3), (10, 4, 3), BEAM)
    b.box((5, 1, 6), (9, 1, 6), BEAM)
    b.put(5, 2, 6, "potted_bamboo")
    b.lamp(9, 2, 6, False)
    b.box((6, 1, 8), (7, 1, 10), "red_carpet")
    for x in (4, 5):
        b.stair(x, 1, 10, "spruce_stairs", "south")
    b.lamp(7, 4, 7)
    b.lamp(8, 8, 9)
    b.box((5, 6, 3), (6, 7, 3), "bookshelf")
    return b


def side_shop(tall):
    b = Lot()
    top, far = (7, 10) if tall else (4, 11)
    b.room(2, 2 if tall else 3, 10, far, top, PLASTER if tall else BRICK)
    if tall:
        b.box((2, 4, 2), (10, 4, 10), BEAM)
        b.flight(3, 4, 4)
        b.lamp(6, 6, 6)
        b.box((5, 1, 3), (8, 2, 3), "bookshelf")
    else:
        b.table(5, 6, "flower_pot")
        b.table(8, 8, "potted_bamboo")
    for i in (3, 4, 8, 9):
        b.window(i, far, 2, 1 if tall else 2)
        b.window(i, 2 if tall else 3)
        if tall:
            b.window(i, far, 5, 2)
            b.window(i, 2, 5, 2)
    for i in (5, 6, 8, 9):
        if tall:
            b.window(10, i, 5, 2, True)
            b.window(2, i, 5, 2, True)
        b.window(10, i, side=True)
        b.window(2, i, side=True)
    for i in range(3, far):
        for x in (2, 10):
            b.put(x, 1, i, STONE)
    for i in (4, 8):
        b.slab(i, 1, far + 1, "dark_oak", "top")
        b.put(i, 2, far + 1, "potted_azalea_bush")
    for i in (2, 5, 7, 10):
        b.post(i, far, 1, top - 1)
    b.door(6, far, opened=True)
    for i in range(2, 11):
        if tall:
            b.slab(i, 4, far + 1, "dark_oak")
        else:
            b.stair(i, 4, far + 1, "dark_prismarine_stairs", "north")
            b.slab(i, 4, far + 2, "dark_prismarine")
    for i in (3, 9):
        b.lamp(i, 3, far + 1)
    b.lamp(6, 3, 6)
    b.roof(2, 10, 2 if tall else 3, far, top + 1)
    return b


def square():
    b = Lot()
    for i in range(2, 12):
        b.slab(i, 1, 1, "polished_andesite")
        b.slab(1, 1, i, "polished_andesite")
    for i in (5, 6, 7):
        b.stair(i, 1, 12, "spruce_stairs", "north")
    b.box((2, 0, 10), (4, 0, 12), "dirt")
    b.post(3, 11, 1, 5, "oak_log")
    for y, r in ((4, 2), (5, 2), (6, 1)):
        for x in range(-r, r + 1):
            for z in range(-r, r + 1):
                if abs(x) + abs(z) <= r + 1 and (y == 6 or x or z):
                    b.put(x + 3, y, z + 11, "azalea_leaves", distance="1",
                          persistent="true", waterlogged="false")
    b.slab(10, 1, 12, "polished_andesite", "top")
    b.lamp(10, 2, 12, False)
    return b


def household(template, resident, foot, head):
    facing = "east" if head[0] > foot[0] else "west"
    for pos, part in ((foot, "foot"), (head, "head")):
        template.block(pos, "minecraft:red_bed", properties={
            "facing": facing, "part": part, "occupied": "false"})
    template.entity(resident, {"id": "minecraft:villager", "Age": 0})


BOOKSELLER = (7, 1, 5), (9, 1, 4), (10, 1, 4)
LECTERN = (7, 1, 6)


def corner_shops():
    t = street(13, bookshop(), side_shop(False), square(), side_shop(True))
    # Keep the doors and both ends of the counter clear.
    t.block(LECTERN, "minecraft:lectern", properties={
        "facing": "north", "has_book": "false", "powered": "false"}, nbt={"id": "minecraft:lectern"})
    household(t, *BOOKSELLER)
    return t


def courtyard(tall):
    b = Lot()
    top = 7 if tall else 3
    b.room(2, 1, 11, 7, top, PLASTER if tall else BRICK)
    if tall:
        b.box((2, 4, 1), (11, 4, 7), BEAM)
        b.flight(3, 3, 4)
        b.lamp(7, 6, 4)
        b.table(7, 3, "potted_bamboo")
    else:
        b.table(5, 3, "potted_azalea_bush")
    for i in (4, 5, 9, 10):
        b.window(i, 7)
        b.window(i, 1)
        if tall:
            b.window(i, 7, 5, 2)
            b.window(i, 1, 5, 2)
    for i in (3, 4, 5):
        b.window(11, i, side=True)
        if tall:
            b.window(11, i, 5, 2, True)
    for i in (2, 6, 8, 11):
        b.post(i, 7, 1, top - 1, BRICK if tall else WOOD)
    b.door(7, 7, opened=True)
    if tall:
        b.lamp(7, 3, 5)
    else:
        b.lamp(3, 2, 2)
    b.roof(2, 11, 1, 7, top + 1)

    # Wash court, side lean-to and the two-leaf stone gateway.
    b.box((2, 0, 8), (11, 0, 11), "andesite")
    b.box((7, 0, 8), (8, 0, 12), STONE)
    for x in (2, 11):
        b.box((x, 1, 8), (x, 2, 12), "stone_bricks")
        for z in range(8, 13):
            b.slab(x, 3, z, "deepslate_tile")
    for x in range(2, 12):
        b.post(x, 12, 1, 2, BRICK)
        b.slab(x, 3, 12, "deepslate_tile")
    for x in (6, 9):
        b.post(x, 12, 1, 3, STONE)
        b.slab(x, 4, 12, "polished_deepslate")
    for x in (7, 8):
        b.door(x, 12, "north", "left" if x == 7 else "right", True, "dark_oak")
        b.put(x, 3, 12, LIME)
        b.slab(x, 4, 12, "polished_deepslate")
    for i in range(6, 10):
        b.slab(i, 3, 13, "deepslate_tile", "top")
    x = 4 if tall else 9
    b.post(x, 11, 1, 3)
    for i in (range(2, 5) if tall else range(9, 12)):
        for z in range(8, 12):
            b.slab(i, 4, z, "deepslate_tile", "top" if z < 10 else "bottom")
    b.put(3 if tall else 10, 1, 9, "water_cauldron", level="3")
    if tall:
        b.post(11, 9, 1, 3)
        b.post(4, 9, 1, 3)
        b.wash(4, 11, 9, 4, [(5, "white"), (6, "light_blue"), (9, "red")])
        b.lamp(3, 3, 11)
    else:
        b.post(4, 9, 1, 1, BEAM)
        b.put(4, 2, 9, "potted_flowering_azalea_bush")
        b.lamp(10, 3, 11)
    return b


def alley():
    b = Lot()
    # The three-block lane runs all the way from the cross street to the back edge.
    b.box((6, 0, 1), (8, 0, 12), "andesite")
    b.box((7, 0, 1), (7, 0, 12), STONE)
    for x, X, wall, top in ((1, 5, PLASTER, 7), (9, 12, BRICK, 3)):
        tall = x == 1
        front = X if tall else x
        b.room(x, 2, X, 11, top, wall)
        if tall:
            b.box((x, 4, 2), (X, 4, 11), BEAM)
            b.flight(2, 4, 4)
            b.lamp(3, 6, 8)
        for z in (2, 6, 9, 11):
            b.post(front, z, 1, top - 1, BRICK if tall else WOOD)
        for z in (3, 4, 7, 8, 10):
            b.window(front, z, side=True)
            if tall:
                b.window(front, z, 5, 2, True)
        for i in range(x + 1, X):
            b.window(i, 11)
            b.window(i, 2)
            if tall:
                b.window(i, 11, 5, 2)
                b.window(i, 2, 5, 2)
        b.door(front, 8 if tall else 5, "west" if tall else "east", opened=True)
        b.lamp(x + 1, 3 if tall else 2, 9)
        b.roof(2, 11, x, X, top + 1, cross=True)
    b.wash(5, 9, 6, 5, [(6, "blue"), (7, "white")])
    b.post(9, 6, 4, 4)
    b.slab(6, 4, 10, "dark_oak")
    b.lamp(6, 3, 10)
    b.lamp(8, 3, 4)
    b.put(9, 2, 10, "potted_flowering_azalea_bush")
    return b


def rear_yard():
    b = Lot()
    b.room(2, 1, 12, 4, 3, PLASTER)
    b.roof(2, 12, 1, 4, 4)
    b.door(5, 4)
    for i in (3, 7, 8, 10, 11):
        b.window(i, 4)
    b.post(9, 4, 1, 2)
    b.lamp(6, 2, 2)
    for i in range(6, 12):
        b.put(12, 1, i, "stone_bricks")
        b.put(12, 2, i, "azalea_leaves", distance="7", persistent="true", waterlogged="false")
    return b


WEAVER = (26, 1, 11), (24, 1, 11), (23, 1, 11)
LOOM = (27, 1, 11)


def lane_houses(occupied=True):
    t = street(12, courtyard(True), alley(), rear_yard(), courtyard(False))
    if occupied:
        t.block(LOOM, "minecraft:loom", properties={"facing": "north"})
        household(t, *WEAVER)
    return t


# Ground-floor households in the two occupied streets.
SITES = {
    "corner_shops": {
        "居民": [BOOKSELLER[0]],
        "床位": [BOOKSELLER[1:]],
        "工位": [LECTERN],
        "留地": (21, 23, 29, 29),
    },
    "lane_houses": {
        "居民": [WEAVER[0]],
        "床位": [WEAVER[1:]],
        "工位": [LOOM],
        "留地": (20, 19, 29, 25),
    },
}


# Offline drawing. Use the repository's blockstate and face reader; add a depth
# buffer for close views, since the eye may be inside the projected bounds.
PAPER = "#f4efe3"
INK = "#233633"
MUTED = "#586761"
RED = "#a5412c"
TEAL = "#126b67"
GOLD = "#ab6918"
AIR = ("minecraft:air", "minecraft:jigsaw")


class Models(VanillaPreview):
    @cache
    def geometry(self, block, props):
        if not block.endswith("_wall_banner"):
            return super().geometry(block, props)
        # The hanging cloth is rendered by a block entity in game. Show its
        # resting outline, dyed with the matching wool colour from the jar.
        face = dict(props)["facing"]
        lo, hi = {
            "south": ((0, -14, 0), (16, 16, 1)), "north": ((0, -14, 15), (16, 16, 16)),
            "west": ((15, -14, 0), (16, 16, 16)), "east": ((0, -14, 0), (1, 16, 16)),
        }[face]
        result = []
        for name in DIRECTIONS:
            points, _ = face_geometry(lo, hi, name)
            result.append((np.array(points) / 16, block, ((0, 0), (16, 0), (16, 16), (0, 16))))
        return result

    @cache
    def pixels(self, texture):
        if texture.endswith("_wall_banner"):
            wool = texture.replace(":", ":block/").replace("_wall_banner", "_wool")
            color = np.array(self.texture(wool, 100).resize((1, 1)))[0, 0]
            cloth = self.texture("entity/banner/base", 100).crop((1, 1, 21, 41)).resize((16, 16))
            return (np.array(cloth) * (color / 255)).astype("uint8")
        tile = np.array(self.texture(texture, 100))
        if texture.endswith("water_still"):
            tile[:, :, :3] = tile[:, :, :3] * (0.32, 0.63, 1)
        return tile


def unit(v):
    return np.asarray(v) / np.linalg.norm(v)


class Scene:
    def __init__(self, template, models):
        self.models = models
        verts, coords, names, self.lamps = [], [], [], []
        self.solid = np.zeros((36, 19, 36), np.float32)
        for (x, y, z), ((block, props), _) in template._blocks.items():
            if block in AIR:
                continue
            faces = models.geometry(block, props)
            if block.endswith(":lantern"):
                self.lamps.append((x + .5, y + .5, z + .5))
            if len(faces) == 6 and block not in ("minecraft:glass", "minecraft:azalea_leaves"):
                self.solid[x + 2, y + 2, z + 2] = 1
            for points, name, uv, *_ in faces:
                verts.append(np.asarray(points) + (x, y, z))
                coords.append(uv)
                names.append(name)
        self.verts = np.array(verts)
        self.uv = np.array(coords)
        self.names = names
        a, b, _, d = self.verts.transpose(1, 0, 2)
        normals = np.cross(d - a, b - a)
        self.n = normals / np.linalg.norm(normals, axis=1)[:, None]
        self.center = (a + self.verts[:, 2]) * .5
        self.sun = unit((.48, 1, .28))
        self.shadow = self.render((1280, 1280), (16, 4, 16) + self.sun * 50,
                                  (16, 4, 16), span=48, shadow=True)

    def render(self, size, eye, aim, *, span=None, fov=74, cut=15, shadow=False):
        """Horizontal FOV for perspective, world width for orthographic views."""
        w, h = size
        eye = np.asarray(eye)
        forward = unit(np.asarray(aim) - eye)
        right = unit(np.cross(forward, [0, 0, -1] if abs(forward[1]) > .999 else [0, 1, 0]))
        basis = np.array([right, np.cross(forward, right), forward])
        scale = w / span if span else .5 * w / tan(radians(fov / 2))
        if shadow:
            self.sun_matrix = basis * np.array([[scale], [scale], [1]])
            self.sun_eye = eye
        towards = -forward if span else eye - self.center
        visible = ((self.n * towards).sum(axis=1) > 1e-6) & (self.center[:, 1] <= cut)
        indices = np.flatnonzero(visible)
        camera = (self.verts[indices] - eye) @ basis.T
        z = camera[:, :, 2]
        xy = camera[:, :, :2] * scale
        if not span:
            xy /= z.clip(.01)[:, :, None]
        xy += (w / 2, h / 2)
        bounds = np.concatenate((np.floor(xy.min(axis=1)), np.ceil(xy.max(axis=1))), axis=1)
        bounds = bounds.clip(0, (w, h, w, h)).astype(int)
        active = (z.max(axis=1) > .04) & (bounds[:, 2] > bounds[:, 0]) & (bounds[:, 3] > bounds[:, 1])
        order = np.flatnonzero(active)
        order = order[np.argsort(z[order].mean(axis=1))]
        # Invert the projected face basis once per quad. For a perspective
        # camera the homogeneous third coordinate is inverse distance.
        p = camera[order].copy()
        p[:, :, :2] *= scale
        if span:
            p[:, :, 2] = 1
        p[:, :, :2] += p[:, :, 2:] * (w / 2, h / 2)
        matrix = np.stack((p[:, 1] - p[:, 0], p[:, 3] - p[:, 0], p[:, 0]), axis=2)
        inverse = np.linalg.inv(matrix)
        depth = np.full((h, w), np.inf, np.float32)
        ids = np.full((h, w), -1, np.int32)
        colors = np.zeros((h, w, 3), np.uint8)
        for k, inv in zip(order, inverse):
            i = indices[k]
            x0, y0, x1, y1 = bounds[k]
            patch = depth[y0:y1, x0:x1]
            if z[k].min() >= patch.max():
                continue
            x = np.arange(x0, x1) + .5
            y = np.arange(y0, y1)[:, None] + .5
            u, v, r = (a * x + b * y + c for a, b, c in inv)
            if span:
                dist = z[k, 0] + u * (z[k, 1] - z[k, 0]) + v * (z[k, 3] - z[k, 0])
            else:
                dist = 1 / r.clip(min=1.e-9)
                u *= dist
                v *= dist
            ys, xs = np.nonzero((u >= -1e-7) & (u < 1) & (v >= -1e-7) & (v < 1)
                                & (dist > .04) & (dist < patch))
            if not xs.size:
                continue
            base, du, _, dv = self.uv[i]
            uv = base + u[ys, xs, None] * (du - base) + v[ys, xs, None] * (dv - base)
            tx, ty = uv.clip(0, 15.9999).astype(int).T
            rgba = self.models.pixels(self.names[i])[ty, tx]
            opaque = rgba[:, 3] > 100
            ys, xs = ys[opaque], xs[opaque]
            patch[ys, xs] = dist[ys, xs]
            if not shadow:
                ids[y0 + ys, x0 + xs] = i
                colors[y0 + ys, x0 + xs] = rgba[opaque, :3]
        if shadow:
            return depth
        if span:
            colors[ids < 0] = (244, 239, 227)
        else:
            sky = np.linspace((134, 189, 218), (244, 241, 218), h).astype(np.uint8)
            sy, sx = np.nonzero(ids < 0)
            colors[sy, sx] = sky[sy]
        for row in range(0, h, 64):
            y, x = np.nonzero(ids[row:row + 64] >= 0)
            y += row
            d = depth[y, x]
            factor = (1 if span else d) / scale
            pos = np.stack(((x + .5 - w / 2) * factor, (y + .5 - h / 2) * factor, d), axis=1)
            world = pos @ basis + eye
            normal = self.n[ids[y, x]]
            colors[y, x] = self.light(world, normal, colors[y, x], cut)
        return Image.fromarray(colors)

    def light(self, world, normal, rgb, cut):
        if cut < 15:
            return rgb
        # Warm lanterns, cool skylight, and a directional depth map from the same mesh.
        p = world + .055 * normal
        a, b, c = ((p - self.sun_eye) @ self.sun_matrix.T).T
        half = self.shadow.shape[0] // 2
        lit = self.shadow[(b + half).astype(int), (a + half).astype(int)] >= c - .055
        ambient = .79 + .09 * normal[:, 1] - .055 * abs(normal[:, 0])
        # Sample occupancy around the point just outside the face for contact shadows.
        for axis in range(3):
            for sign in (-1, 1):
                q = (p + 2).astype(int)
                q[:, axis] = (p[:, axis] + 2 + sign * .22).astype(int)
                ambient -= .085 * self.solid[tuple(q.T)] * (1 - abs(normal[:, axis]))
        sun = lit * (.12 + .23 * (normal @ self.sun).clip(min=0))
        warm = np.zeros(len(world))
        for lamp in self.lamps:
            delta = world - lamp
            r2 = np.einsum("ij,ij->i", delta, delta)
            warm += .6 * (1 - r2 / 15).clip(min=0) ** 3
        light = ambient[:, None] * (.97, 1., 1.04) + sun[:, None] * (1.1, .99, .79)
        light += warm[:, None] * (1., .61, .22)
        return (rgb * light + warm[:, None] * (16, 8, 3)).clip(0, 255)


TITLES = {"corner_shops": "街角店铺", "lane_houses": "里弄住宅"}
# NW, NE, SW, SE. These are the transformed NW corners of the bounding boxes.
TILES = (("corner_shops", 0, 0, 0), ("lane_houses", 1, 32, -1),
         ("lane_houses", 3, 1, 32), ("corner_shops", 2, 33, 31))
VIEWS = {
    "corner_shops": (
        ("shop-walk", "街口望向书店", "双扇门退入转角，两侧挑檐下都能进店。",
         (21.3, 2.62, 21.4), (9, 7.4, 9), 83),
        ("shop-interior", "书店内堂", "柜后可站人，西侧木梯通往二楼。",
         (10.55, 2.62, 8.7), (6.8, 2.27, 4.5), 88),
        ("shop-porch", "转角门廊", "木柱和双灯框出入口，红毯止于人行道内。",
         (17.8, 2.62, 14.8), (10, 4.3, 10), 81)),
    "lane_houses": (
        ("lane-walk", "从东巷望向街口", "三格宽的小巷直通主街，木杆下留出步行净空。",
         (30.9, 2.62, 7.82), (20, 3.45, 7.2), 78),
        ("lane-court", "天井晾衣处", "从石框门内望向正屋，晾衣杆下可穿行。",
         (8.35, 2.62, 11.85), (6.7, 3.45, 6), 101),
        ("lane-gate", "沿街院门", "石框双扇门连通街面与天井，正屋在院墙后。",
         (12, 2.62, 19.8), (6.7, 4.9, 8), 79)),
}


@cache
def font(size, bold):
    return preview_font(size, bold=bold)


def label(draw, x, y, text, size=26, color=INK, bold=False, anchor="lm"):
    draw.text((x, y), text, fill=color, font=font(size, bold), anchor=anchor)


def plate(name, title, subtitle, image):
    w, h = image.size
    page = Image.new("RGB", (w + 96, h + 192), PAPER)
    d = ImageDraw.Draw(page)
    label(d, 48, 56, title, 39, INK, True)
    label(d, w + 48, 56, "第 37 批   /   离线预览", 24, RED, True, "rm")
    page.paste(image, (48, 104))
    label(d, 48, h + 147, subtitle, 25, MUTED)
    page.save(PLATES / (name + ".png"))


def fit(image, size):
    return image.resize(size, Image.Resampling.LANCZOS)


def plan(name, scene):
    data = SITES[name]
    unit = 30
    side = 32 * unit
    cut = scene.render((side, side), (16, 40, 16), (16, 0, 16), span=32, cut=3)
    page = Image.new("RGB", (1620, 1032), PAPER)
    page.paste(cut, (48, 48))
    d = ImageDraw.Draw(page, "RGBA")

    def xy(x, z):
        return 48 + x * unit, 48 + z * unit

    for tick in (*range(0, 32, 4), 31):
        t = 48 + tick * unit + unit // 2
        label(d, t, 22, str(tick), 20, MUTED, anchor="mm")
        label(d, 20, t, str(tick), 20, MUTED, anchor="mm")
    x, z, X, Z = data["留地"]
    d.rectangle((*xy(x, z), *xy(X + 1, Z + 1)), "#e2a13736", GOLD, 4)
    label(d, *xy((x + X + 1) / 2, (z + Z + 1) / 2), f"预留   {X+1-x} × {Z+1-z}",
          26, INK, True, "mm")
    d.rectangle((*xy(14, 14), *xy(18, 18)), "#ffffffaa", TEAL, 4)
    label(d, *xy(16, 16), "路口", 26, TEAL, True, "mm")
    for x, z in ((15, 0), (31, 15), (16, 31), (0, 16)):
        d.rectangle((*xy(x, z), *xy(x + 1, z + 1)), TEAL, PAPER, 2)
    label(d, 1060, 70, "北 ↑     东 →", 31, INK, True)
    label(d, 1060, 118, "图上横轴 X、纵轴 Z，坐标含高度 Y。", 23, MUTED)
    row = 184
    for kind, prefix, color in (("居民", "R", TEAL), ("工位", "W", GOLD), ("床位", "B", RED)):
        heading = {"居民": "居民站位", "工位": "主要工位", "床位": "床尾 → 床头"}[kind]
        label(d, 1060, row, heading, 26, color, True)
        row += 48
        for i, site in enumerate(data[kind], 1):
            tag = f"{prefix}{i}"
            position = site
            text = str(site)
            if kind == "床位":
                position, head = site
                text = f"{position}   →   {head}"
                a, b = xy(head[0], head[2])
                d.rectangle((a, b, a + unit, b + unit), PAPER, RED, 5)
            x, _, z = position
            a, b = xy(x + .5, z + .5)
            d.ellipse((a - 18, b - 18, a + 18, b + 18), color, PAPER, 2)
            label(d, a, b, tag, 16, PAPER, True, "mm")
            label(d, 1060, row, tag, 22, color, True)
            label(d, 1130, row, text, 23)
            row += 40
        row += 26
    label(d, 1060, 959, "青色方格为拼图接口。", 22, TEAL, True)
    label(d, 1060, 997, "居民自行认领床位和工位。", 21, MUTED)
    plate(name + "-plan", TITLES[name] + "   /   首层与住户",
          "平面截至 y = 2。无人里弄变体不放置居民、床或织布机。", page)


def mosaic(roofs):
    size = 20
    side = 65 * size
    image = Image.new("RGB", (side, side), "#ded9cb")
    for name, turns, x, z in TILES:
        tile = roofs[name].rotate(-90 * turns)
        image.paste(tile, (x * size, (z + 1) * size))
    d = ImageDraw.Draw(image, "RGBA")

    def rect(x, z, w, h, *args):
        d.rectangle((x * size, (z + 1) * size, (x + w) * size - 1, (z + h + 1) * size - 1), *args)

    for _, _, x, z in TILES:
        rect(x, z, 32, 32, None, "#363d3d90", 2)
        rect(x + 14, z, 4, 32, "#13868432")
        rect(x, z + 14, 32, 4, "#13868432")
        rect(x + 14, z + 14, 4, 4, TEAL, PAPER, 2)
        label(d, (x + 16) * size, (z + 17) * size, "路口", 23, PAPER, True, "mm")
    # Each connector pair lies in the central cell of the common three-wide strip.
    for x, z, w, h in ((31, 14, 2, 3), (15, 31, 3, 2), (47, 30, 3, 2), (32, 46, 2, 3)):
        rect(x, z, w, h, "#ffd78f94", RED, 4)
    rect(32, 31, 1, 1, GOLD)
    page = Image.new("RGB", (1880, side), PAPER)
    page.paste(image)
    d = ImageDraw.Draw(page)
    x = 1352
    label(d, x, 36, "北 ↑     顺时针旋转", 32, INK, True)
    label(d, x, 99, "方位        街区       旋转       起点 (X, Z)", 23, MUTED)
    for i, ((name, turns, a, b), side_name) in enumerate(zip(TILES, ("西北", "东北", "西南", "东南"))):
        y = 161 + i * 52
        label(d, x, y, side_name, 24)
        label(d, x + 102, y, TITLES[name][:2], 24)
        label(d, x + 207, y, f"{turns * 90}°", 24)
        label(d, x + 319, y, str((a, b)), 24)
    label(d, x, 422, "东西向接缝放大", 29, RED, True)
    zoom = image.crop((28 * size, 12 * size, 36 * size, 19 * size))
    page.paste(zoom.resize((480, 420), Image.Resampling.NEAREST), (x, 480))
    for y, text in enumerate(("青色为四格主路，红框为三格重合段。",
                              "向东拼接时，右块向北错开一格。",
                              "向南拼接时，下块向东错开一格。")):
        label(d, x, 956 + 46 * y, text, 24, TEAL)
    label(d, x, 1164, "中央赭色格  (32, 31)", 26, GOLD, True)
    label(d, x, 1216, "四块边角间保留原地形，未覆盖道路。", 23, MUTED)
    plate("rotation-2x2", "四向拼接   /   2 × 2 俯视图",
          "起点取旋转后包围盒的西北角。图中 Z 从 −1 到 63，最上方一行对应 Z = −1。", page)
    return image


def overview(pictures, stitched):
    sheet = Image.new("RGB", (2200, 2990), PAPER)
    d = ImageDraw.Draw(sheet)
    label(d, 60, 74, "都市街巷", 64, INK, True)
    label(d, 373, 87, "第 39 批     /     城市街区模板", 30, MUTED)
    label(d, 2140, 82, "离线预览     ·     Minecraft 26.3", 30, RED, True, "rm")
    d.line((60, 146, 2140, 146), INK, 3)
    for x, name, color, index, caption in (
        (60, "corner_shops", RED, "01", "书店双门退入街角，红白挑檐沿着两面连窗展开。"),
        (1120, "lane_houses", TEAL, "02", "从东巷看向主街，三格宽的石路穿过晾衣杆下方。"),
    ):
        label(d, x, 207, index, 37, color, True)
        label(d, x + 80, 203, TITLES[name], 43, INK, True)
        label(d, x + 1020, 209, name + ".nbt", 28, MUTED, anchor="rm")
        sheet.paste(fit(pictures[VIEWS[name][0][0]], (1020, 612)), (x, 258))
        label(d, x, 914, caption, 28, INK)
        iso, dimensions = pictures[name]
        sheet.paste(fit(iso, (1020, 816)), (x, 942))
        label(d, x, 1765, "东南斜视    /    " + dimensions, 27, MUTED, True)
    d.line((60, 1820, 2140, 1820), INK, 3)
    label(d, 60, 1887, "店堂与天井", 37, INK, True)
    label(d, 1120, 1887, "四向拼接    /    2 × 2", 37, INK, True)
    label(d, 2140, 1887, "北 ↑", 28, TEAL, True, "rm")
    for i, (key, caption) in enumerate((("shop-interior", "书店内堂    /    柜台设讲台，柜后设一张床。"),
                                        ("lane-court", "正屋前院    /    石门内的天井兼作晾衣处。"))):
        y = 1940 + i * 518
        photo = fit(pictures[key], (1020, 612))
        sheet.paste(photo.crop((0, 76, 1020, 516)), (60, y))
        label(d, 60, y + 479, caption, 26, INK)
    sheet.paste(fit(stitched, (950, 950)), (1155, 1940))
    label(d, 1120, 2937, "青色主路宽四格，红框处错开一格后仍有三格重合。", 26, TEAL, True)
    sheet.save(PLATES.with_suffix(".png"))


def notes(templates):
    lines = [
        "# 都市街巷 · 接口与落点（离线预览）", "",
        "在本工作树根目录运行 `python -I beatjap-world/tools/city_street.py`。"
        "使用 Python 3.10、Pillow、NumPy 和指定的 26.3 客户端 jar。", "",
        "## 坐标与道路", "",
        "本地坐标顺序为 (x, y, z)，均从 0 起算。北为 −Z，东为 +X。"
        "地坪方块在 y=0，站立脚位在 y=1，步行图视点高度为 2.62。"
        "道路为 x 或 z 在 14…17 的平滑石头，十字路口为两者的交集，路心无占位砖。", "",
        "| 边 | 接口坐标 | orientation | name / target | pool |",
        "| --- | --- | --- | --- | --- |",
    ]
    for pos, ((block, props), nbt) in templates["corner_shops"]._blocks.items():
        if block == "minecraft:jigsaw":
            face = dict(props)["orientation"]
            side = dict(zip(DIRECTIONS, "北东南西"))[face.split("_")[0]]
            lines.append(f"| {side} | {pos} | {face} | {nbt['name']} | {nbt['pool']} |")
    lines += [
        "", "两套模板均沿用 city_block 的接口。name 与 target 相同，joint 为 `aligned`，"
        "final_state 为 `minecraft:air`。净空按拼图接口处理后计算。", "",
        "俯视图用旋转后包围盒的西北角作起点，坐标为 (X,Z)。向东平移 (32,−1)，"
        "向南平移 (1,32)，每段接缝的主路重合三格。", "",
    ]
    for name, turns, x, z in TILES:
        lines.append(f"- {TITLES[name]}，顺时针 {turns * 90}°，起点 ({x}, {z})")
    lines += [
        "", "顺时针 90° 时 (x,z) 变为 (31−z,x)，然后加起点。四块之间的 (32,31) "
        "位于非道路角点，未被任何模板覆盖，保留原地形。", "",
        "两份模板各有一名无业成年人。床位按床尾、床头顺序给出。"
        "lane_houses_empty 保留天井水锅和晾衣处，不放居民、床或织布机。", "",
    ]
    for name, t in templates.items():
        ids = sorted({block.split(":")[1] for (block, _), _ in t._blocks.values() if block not in AIR})
        lines += [f"## {TITLES[name]} · {name}.nbt · {dimensions(t)}", ""]
        if name == "corner_shops":
            lines.append("主店从 (10…11,1,9) 进门。西侧楼梯向北上行，二楼脚位 y=6。"
                         "东北茶铺与西南小店的门分别在 (20,1,6)、(10,1,25)。")
        else:
            lines.append("西北院门在 (7…8,1,12)，正屋门在 (7,1,7)，二楼脚位 y=5。"
                         "东侧通巷为 x=18…31、z=6…8，两户侧门在 (23,1,5)、(26,1,9)。")
        data = SITES[name]
        x, z, X, Z = data["留地"]
        lines += ["", f"东南预留地 x={x}…{X}、z={z}…{Z}，共 {X+1-x} × {Z+1-z} 格。", ""]
        for kind, prefix in (("居民", "R"), ("床位", "B"), ("工位", "W")):
            for i, site in enumerate(data[kind], 1):
                where = f"{site[0]} → {site[1]}" if kind == "床位" else str(site)
                lines.append(f"- {prefix}{i} {kind} {where}")
        lines += ["", f"原版方块 {len(ids)} 种（另含 air 和 jigsaw，省略 minecraft 命名空间）",
                  "", "、".join(f"`{block}`" for block in ids), ""]
    lines += ["## 图像说明", "",
              "所有图均由写入 NBT 的同一份方块数据绘制。使用客户端方块模型与原版贴图，"
              "灯光、阴影与静止的晾衣布面为离线近似。拼接图与点位图的色块为图注，未写进结构。"
              "游戏内的职业和住处由村民自行认领。"]
    (PLATES / "接口说明.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def dimensions(t):
    return " × ".join(map(str, t.size))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    args = parser.parse_args()
    city_block().write(OUTPUT / "city/block.nbt")
    lane_houses(occupied=False).write(OUTPUT / "city/lane_houses_empty.nbt")
    templates = {"corner_shops": corner_shops(), "lane_houses": lane_houses()}
    for name, t in templates.items():
        t.write(OUTPUT / "city" / (name + ".nbt"))
    if not args.preview:
        return
    PLATES.mkdir(parents=True, exist_ok=True)
    pictures, roofs = {}, {}
    with ZipFile(args.client_jar) as archive:
        models = Models(archive)
        for name, t in templates.items():
            print(name, t.size, len({state[0] for state, _ in t._blocks.values() if state[0] not in AIR}))
            scene = Scene(t, models)
            for key, title, caption, eye, aim, fov in VIEWS[name]:
                photo = fit(scene.render((2250, 1350), eye, aim, fov=fov), (1500, 900))
                pictures[key] = photo
                plate(key, TITLES[name] + "   /   " + title, caption, photo)
            iso = fit(scene.render((2160, 1728), (52, 53, 66), (16, 4.2, 16), span=47), (1500, 1200))
            pictures[name] = iso, dimensions(t)
            plate(name + "-oblique", TITLES[name] + "   /   东南斜视",
                  dimensions(t) + " 格     ·     近景为东南预留地。", iso)
            plan(name, scene)
            roofs[name] = scene.render((640, 640), (16, 40, 16), (16, 0, 16), span=32)
    overview(pictures, mosaic(roofs))
    notes(templates)


if __name__ == "__main__":
    main()
