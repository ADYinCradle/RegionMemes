"""Build the six humor v3 templates and their contact sheet with Python 3.10 and Pillow."""

from math import sqrt
import os
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageColor, ImageDraw, ImageFont

# Isolated Python does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_nbt import Template


MODULE = Path(__file__).resolve().parents[1]
OUTPUT = MODULE / "src/main/resources/data/beatjap_world/structure/humor"
PREVIEW = MODULE.parent / "_preview/humor_v3_structures.png"
SEED = 5023


class Structure(Template):
    """Use inclusive cuboids. The front faces +Z, and the ground layer is y=0."""

    def put(self, x, y, z, material, *, nbt=None, **properties):
        self.block((x, y, z), f"minecraft:{material}", properties=properties, nbt=nbt)

    def box(self, low, high, material, **properties):
        x0, y0, z0 = low
        x1, y1, z1 = high
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1):
                    self.put(x, y, z, material, **properties)

    def shell(self, low, high, material):
        x0, y0, z0 = low
        x1, y1, z1 = high
        self.box(low, high, material)
        # Write interior air explicitly to clear terrain on placement.
        self.box((x0 + 1, y0, z0 + 1), (x1 - 1, y1, z1 - 1), "air")

    def stair(self, x, y, z, material, facing, *, half="bottom"):
        self.put(x, y, z, material, facing=facing, half=half, shape="straight", waterlogged="false")

    def pane(self, x, y, z, *connections):
        sides = {direction: str(direction in connections).lower()
                 for direction in ("north", "east", "south", "west")}
        self.put(x, y, z, "glass_pane", waterlogged="false", **sides)


def northeast_rust_factory():
    building = Structure((21, 13, 17))
    rng = Random(SEED)
    for z in range(17):
        for x in range(21):
            material = "smooth_stone" if rng.randrange(5) else "andesite"
            if z >= 14 or x in (0, 20) or z == 0:
                material = "gravel" if rng.randrange(4) else "andesite"
            building.put(x, 0, z, material)

    building.shell((1, 1, 1), (19, 1, 12), "bricks")
    building.shell((1, 2, 1), (19, 6, 12), "waxed_exposed_copper")
    for z in (1, 12):
        for x in (1, 7, 13, 19):
            building.box((x, 1, z), (x, 6, z), "bricks")
        for x in (2, 8, 14):
            building.box((x, 5, z), (x + 2, 5, z), "waxed_exposed_cut_copper")
    for x in (1, 19):
        building.box((x, 1, 6), (x, 6, 6), "bricks")
        for z in (2, 7, 11):
            building.put(x, 2, z, "brown_terracotta")

    # Broken two-high ribbon windows. Keep pane contacts on surviving edges.
    for x0 in (3, 15):
        for z in (1, 12):
            building.box((x0, 3, z), (x0 + 2, 4, z), "air")
            for dx, y, sides in ((0, 3, ("west", "east")), (1, 3, ("west",)), (2, 4, ("east",))):
                building.pane(x0 + dx, y, z, *sides)
    for x in (1, 19):
        for z0 in (3, 8):
            building.box((x, 3, z0), (x, 4, z0 + 2), "air")
            building.pane(x, 4, z0, "north", "south")
            building.pane(x, 4, z0 + 1, "north")
            building.pane(x, 3, z0 + 2, "south")

    building.box((9, 1, 12), (11, 4, 12), "air")
    for x in (8, 12):
        building.box((x, 1, 12), (x, 5, 12), "deepslate_bricks")
    building.box((9, 5, 12), (11, 5, 12), "deepslate_bricks")
    building.box((9, 0, 13), (11, 0, 16), "smooth_stone")
    for x0, x1 in ((2, 3), (5, 7), (13, 15), (17, 18)):
        for x in range(x0, x1 + 1):
            building.stair(x, 1, 14, "spruce_stairs", "north")

    # Two low sawtooth bays, with a narrow vertical light above each high wall.
    for z in range(14):
        course = z % 7
        y = 7 + (course >= 4)
        for x in range(21):
            if course in (2, 3, 6):
                building.put(x, y, z, "waxed_exposed_cut_copper")
            else:
                building.put(x, y, z, "waxed_exposed_cut_copper_slab", type="bottom", waterlogged="false")
        if 1 <= z <= 12 and y == 8:
            building.box((2, 7, z), (18, 7, z), "air")
            for x in (1, 19):
                building.put(x, 7, z, "bricks")
        if course == 6:
            for x in range(1, 20):
                if x in (1, 7, 13, 19):
                    building.put(x, 7, z, "bricks")
                else:
                    building.pane(x, 7, z, "west", "east")
    for x, y, z in ((16, 8, 5), (17, 8, 5), (17, 8, 4), (5, 7, 11)):
        building.put(x, y, z, "air")

    building.box((3, 7, 3), (4, 11, 4), "bricks")
    building.box((3, 12, 3), (4, 12, 4), "deepslate_bricks")
    building.put(4, 11, 4, "air")
    building.put(4, 12, 4, "air")
    return building


def coal_boss_mansion():
    mansion = Structure((19, 10, 16))
    mansion.box((0, 0, 0), (18, 0, 15), "gravel")
    mansion.box((1, 0, 1), (17, 0, 14), "stone_bricks")
    mansion.box((1, 1, 1), (17, 1, 12), "smooth_sandstone")
    mansion.box((5, 1, 12), (13, 1, 13), "smooth_quartz")
    for x in range(5, 14):
        mansion.stair(x, 1, 14, "smooth_quartz_stairs", "north")

    mansion.shell((2, 2, 2), (16, 5, 11), "smooth_sandstone")
    mansion.shell((2, 2, 2), (16, 2, 11), "stone_bricks")
    for x, y, z in ((16, 2, 5), (16, 2, 8), (2, 2, 6), (5, 2, 2), (12, 2, 2)):
        mansion.put(x, y, z, "cracked_stone_bricks")
    for z in (2, 11):
        for x in (4, 6, 12, 14):
            for y in (3, 4):
                mansion.pane(x, y, z, "west", "east")
    for x in (2, 16):
        for z in (4, 7, 9):
            for y in (3, 4):
                mansion.pane(x, y, z, "north", "south")
    mansion.box((8, 2, 11), (10, 4, 11), "air")

    # Four pale columns carry the gold-studded portico.
    for x in (5, 7, 11, 13):
        mansion.box((x, 2, 13), (x, 5, 13), "quartz_pillar", axis="y")
        mansion.put(x, 2, 13, "smooth_quartz")
        mansion.put(x, 5, 13, "smooth_quartz")
    for x in (5, 13):
        mansion.put(x, 2, 13, "gold_block")
    mansion.box((5, 6, 11), (13, 6, 13), "smooth_quartz")
    for x in (5, 9, 13):
        mansion.put(x, 6, 13, "gold_block")
    mansion.box((4, 7, 11), (14, 7, 14), "deepslate_tile_slab", type="bottom", waterlogged="false")

    mansion.shell((1, 6, 1), (17, 6, 12), "smooth_quartz")
    for inset in range(3):
        low_x, high_x = 1 + inset, 17 - inset
        low_z, high_z = 1 + inset, 11 - inset
        y = 7 + inset
        for z in range(low_z, high_z + 1):
            for x in range(low_x, high_x + 1):
                if x in (low_x, high_x) or z in (low_z, high_z):
                    mansion.put(x, y, z, "deepslate_tile_slab", type="bottom", waterlogged="false")
                else:
                    mansion.put(x, y, z, "deepslate_tiles")
    return mansion


def subei_shacks():
    quarter = Structure((26, 5, 21))
    rng = Random(SEED)
    for z in range(21):
        for x in range(26):
            material = "dirt_path" if 8 <= z <= 10 or 12 <= x <= 13 else "coarse_dirt"
            if rng.randrange(7) == 0:
                material = "packed_mud"
            quarter.put(x, 0, z, material)

    # (x, z, width, depth, entrance, roof material, lean-to), in three staggered rows.
    huts = (
        (1, 2, 4, 4, "south", "bamboo_mosaic_slab", True),
        (6, 1, 5, 4, "south", "mud_brick_slab", False),
        (14, 2, 4, 4, "south", "bamboo_mosaic_slab", True),
        (19, 3, 5, 4, "south", "spruce_slab", False),
        (0, 11, 4, 3, "north", "bamboo_mosaic_slab", False),
        (5, 12, 4, 4, "north", "bamboo_mosaic_slab", True),
        (10, 11, 3, 4, "north", "mud_brick_slab", False),
        (15, 11, 4, 3, "north", "spruce_slab", True),
        (21, 10, 4, 4, "south", "bamboo_mosaic_slab", True),
        (1, 16, 4, 4, "south", "mud_brick_slab", True),
        (7, 17, 4, 3, "south", "bamboo_mosaic_slab", False),
        (14, 16, 5, 4, "south", "bamboo_mosaic_slab", True),
        (21, 16, 4, 4, "south", "spruce_slab", False),
    )
    for x0, z0, w, d, door, roof, lean_to in huts:
        x1, z1 = x0 + w - 1, z0 + d - 1
        quarter.box((x0, 0, z0), (x1, 0, z1), "packed_mud")
        quarter.shell((x0, 1, z0), (x1, 1, z1), "mud_bricks")
        quarter.shell((x0, 2, z0), (x1, 2, z1), "bamboo_mosaic")
        for x in (x0, x1):
            for z in (z0, z1):
                quarter.put(x, 2, z, "stripped_bamboo_block", axis="y")
        quarter.box((x0 + w // 2, 1, z1 if door == "south" else z0),
                    (x0 + w // 2, 2, z1 if door == "south" else z0), "air")
        if door == "north" and w > 3:
            quarter.put(x0 + 1, 2, z1, "air")

        # The upper half of a lean-to has a low mud curb under the lifted roof.
        ridge = (z0 + z1) // 2
        for z in range(z0, z1 + 1):
            raised = lean_to and z <= ridge
            for x in range(x0, x1 + 1):
                if raised:
                    border = x in (x0, x1) or z in (z0, ridge)
                    quarter.put(x, 3, z, "packed_mud" if border else "air")
                patch = x == x0 + 1 and z == z1 and roof == "bamboo_mosaic_slab"
                quarter.put(x, 4 if raised else 3, z, "mud_brick_slab" if patch else roof,
                            type="bottom", waterlogged="false")
        if z1 - z0 >= 3 and door == "south":
            quarter.put(x0 + w // 2, 3, z1 + 1, roof, type="bottom", waterlogged="false")
    return quarter


def capital_checkpoint():
    gate = Structure((17, 5, 15))
    gate.box((0, 0, 0), (16, 0, 14), "gravel")
    gate.box((4, 0, 0), (11, 0, 14), "gray_concrete")
    for x in (3, 12):
        gate.box((x, 0, 0), (x, 0, 14), "smooth_stone")
    for z in (1, 2, 5, 6, 12, 13):
        gate.put(7, 0, z, "white_concrete")
    gate.box((4, 0, 10), (11, 0, 10), "yellow_terracotta")

    # A low barricade and a raised boom leave a staggered inspection route.
    for y, z, start in ((1, 5, 4), (2, 8, 8)):
        for dx in range(4):
            stripe = "red_nether_brick_slab" if dx % 2 == 0 else "smooth_quartz_slab"
            gate.put(start + dx, y, z, stripe, type="bottom", waterlogged="false")
    for x, z in ((3, 5), (12, 8), (3, 11), (12, 11)):
        gate.put(x, 1, z, "black_concrete")
        gate.put(x, 2, z, "yellow_terracotta")

    gate.box((12, 0, 4), (16, 0, 10), "polished_andesite")
    gate.shell((13, 1, 5), (16, 3, 9), "white_terracotta")
    gate.shell((13, 1, 5), (16, 1, 9), "cyan_terracotta")
    for z in (5, 9):
        for x in (14, 15):
            gate.pane(x, 2, z, "west", "east")
    for x in (13, 16):
        for z in (6, 7, 8):
            gate.pane(x, 2, z, "north", "south")
    gate.box((16, 1, 7), (16, 2, 7), "air")
    gate.pane(16, 2, 6, "north")
    gate.pane(16, 2, 8, "south")
    gate.box((12, 4, 4), (16, 4, 10), "smooth_quartz_slab", type="bottom", waterlogged="false")
    gate.box((12, 3, 4), (16, 3, 4), "cyan_terracotta")
    gate.box((12, 3, 10), (16, 3, 10), "cyan_terracotta")
    return gate


def han_tomb():
    # Place the local y=7 cover at grade. Dig through it to find the stair shaft.
    tomb = Structure((11, 8, 14))
    tomb.box((0, 0, 0), (10, 7, 8), "dirt")
    tomb.box((2, 0, 9), (8, 7, 13), "dirt")
    tomb.box((1, 0, 1), (9, 5, 7), "tuff_bricks")
    tomb.box((2, 1, 2), (8, 3, 6), "air")
    tomb.box((3, 4, 2), (7, 4, 6), "air")
    for z in range(2, 7):
        tomb.stair(2, 4, z, "tuff_brick_stairs", "west", half="top")
        tomb.stair(8, 4, z, "tuff_brick_stairs", "east", half="top")
    for x in (3, 5, 7):
        tomb.put(x, 2, 1, "chiseled_tuff_bricks")
        tomb.put(x, 0, 4, "polished_tuff")
    tomb.box((4, 1, 2), (6, 1, 2), "polished_tuff")
    tomb.put(5, 2, 2, "chest", facing="south", type="single", waterlogged="false",
             nbt={"id": "minecraft:chest"})

    for z in range(7, 14):
        y = max(0, z - 8)
        tomb.box((3, y, z), (7, y + 2, z), "tuff_bricks")
        tomb.box((4, y + 1, z), (6, min(y + 3, 6), z), "air")
        if 9 <= z <= 12:
            for x in (4, 5, 6):
                tomb.stair(x, y, z, "tuff_brick_stairs", "south")
    # Back the upper rung below the cover; the lower one rests against the landing.
    tomb.put(5, 6, 13, "tuff_bricks")
    tomb.box((5, 5, 12), (5, 6, 12), "ladder", facing="north", waterlogged="false")
    tomb.box((3, 4, 7), (7, 4, 7), "chiseled_tuff_bricks")
    tomb.box((0, 7, 0), (10, 7, 8), "coarse_dirt")
    tomb.box((2, 7, 9), (8, 7, 13), "coarse_dirt")
    return tomb


def nanning_project_house():
    home = Structure((13, 8, 13))
    home.box((0, 0, 0), (12, 0, 12), "coarse_dirt")
    home.box((1, 0, 1), (11, 0, 10), "spruce_planks")
    home.box((4, 0, 11), (8, 0, 12), "dirt_path")
    home.shell((1, 1, 1), (11, 4, 10), "white_terracotta")
    home.shell((1, 1, 1), (11, 1, 10), "mud_bricks")
    for x in (1, 11):
        for z in (4, 7):
            home.pane(x, 3, z, "north", "south")
    for x in (3, 9):
        home.pane(x, 3, 10, "west", "east")
    for y, half in ((1, "lower"), (2, "upper")):
        home.put(6, y, 10, "iron_door", facing="south", half=half,
                 hinge="left", open="false", powered="false")

    # Alternating slabs and stairs rise a half block per course toward the ridge.
    for inset in range(6):
        y = 5 + inset // 2
        for x in range(13):
            for z, facing in ((inset, "south"), (11 - inset, "north")):
                if inset % 2 == 0:
                    home.put(x, y, z, "deepslate_tile_slab", type="bottom", waterlogged="false")
                else:
                    home.stair(x, y, z, "deepslate_tile_stairs", facing)
        if y > 5:
            for z in (inset, 11 - inset):
                for x in range(1, 12):
                    home.put(x, y - 1, z, "white_terracotta" if x in (1, 11) else "air")
    home.box((5, 4, 11), (7, 4, 11), "spruce_slab", type="bottom", waterlogged="false")

    home.box((4, 1, 2), (8, 1, 2), "spruce_planks")
    for x in (5, 6, 7):
        home.stair(x, 1, 3, "spruce_stairs", "north")
    home.put(6, 2, 2, "lectern", facing="south", has_book="false", powered="false",
             nbt={"id": "minecraft:lectern"})
    for z in (4, 6, 8):
        for x in (3, 4, 5, 7, 8, 9):
            home.stair(x, 1, z, "oak_stairs", "south")
    return home


SPECS = (
    (northeast_rust_factory, "东北锈铁老厂房", "r05"),
    (coal_boss_mansion, "煤老板宅", "r11"),
    (subei_shacks, "苏北棚区", "r24"),
    (capital_checkpoint, "进京检查站", "r27"),
    (han_tomb, "汉墓", "r28"),
    (nanning_project_house, "南宁项目培训屋", "r18"),
)


# Preview swatches follow the vanilla textures. Stairs and slabs use their parent material.
PREVIEW_COLORS = {
    "smooth_stone": "#a6a39b",
    "andesite": "#8b8a82",
    "gravel": "#9c9489",
    "bricks": "#a16250",
    "waxed_exposed_copper": "#ab7a63",
    "waxed_exposed_cut_copper": "#a57c65",
    "brown_terracotta": "#755542",
    "deepslate_bricks": "#4d4848",
    "spruce": "#86623f",
    "spruce_planks": "#86623f",
    "oak": "#b58f59",
    "stone_bricks": "#8e8c83",
    "cracked_stone_bricks": "#797972",
    "smooth_sandstone": "#d0bd91",
    "smooth_quartz": "#e9e0ce",
    "quartz_pillar": "#e9e2cf",
    "gold_block": "#f1be47",
    "deepslate_tile": "#4b5055",
    "deepslate_tiles": "#4b5055",
    "dirt_path": "#a68757",
    "coarse_dirt": "#8e7253",
    "dirt": "#896648",
    "packed_mud": "#a2805e",
    "mud_bricks": "#947257",
    "mud_brick": "#9d7d60",
    "bamboo_mosaic": "#cbb464",
    "stripped_bamboo_block": "#cabb79",
    "gray_concrete": "#4e5558",
    "white_concrete": "#e2e2d6",
    "yellow_terracotta": "#cb9d45",
    "red_nether_brick": "#9a4f52",
    "black_concrete": "#33383b",
    "polished_andesite": "#94938b",
    "white_terracotta": "#c9a99b",
    "cyan_terracotta": "#5b686a",
    "glass_pane": "#b4d2ce",
    "tuff_bricks": "#7a8172",
    "tuff_brick": "#7a8172",
    "chiseled_tuff_bricks": "#91988a",
    "polished_tuff": "#969c83",
    "ladder": "#b18a50",
    "chest": "#a56e3b",
    "chest_lid": "#ba864d",
    "iron_door": "#c1c6c2",
    "lectern": "#aa8153",
    "latch": "#ded4a4",
    "marker_base": "#89978a",
    "marker_shoes": "#504a4c",
    "marker_legs": "#495b7b",
    "marker_shirt": "#4e9292",
    "marker_skin": "#bd8b65",
    "marker_hair": "#594635",
}


def block_boxes(material, state):
    """Return the local cuboids for the simplified, block-state-driven preview."""
    if material.endswith("_slab"):
        low, high = (0.5, 1) if state["type"] == "top" else (0, 0.5)
        return ((0, low, 0, 1, high, 1, material.removesuffix("_slab")),)
    if material.endswith("_stairs"):
        material = material.removesuffix("_stairs")
        x0, z0, x1, z1 = {
            "north": (0, 0, 1, 0.5), "south": (0, 0.5, 1, 1),
            "west": (0, 0, 0.5, 1), "east": (0.5, 0, 1, 1),
        }[state["facing"]]
        base_low, step_low = (0.5, 0) if state["half"] == "top" else (0, 0.5)
        return ((0, base_low, 0, 1, base_low + 0.5, 1, material),
                (x0, step_low, z0, x1, step_low + 0.5, z1, material))
    if material == "glass_pane":
        west = 0 if state["west"] == "true" else 0.4375
        east = 1 if state["east"] == "true" else 0.5625
        north = 0 if state["north"] == "true" else 0.4375
        south = 1 if state["south"] == "true" else 0.5625
        return ((west, 0, north, east, 1, south, material),)
    if material == "iron_door":
        return ((0, 0, 0.8125, 1, 1, 1, material),)
    if material == "chest":
        return ((0.0625, 0, 0.0625, 0.9375, 0.625, 0.9375, material),
                (0.0625, 0.625, 0.0625, 0.9375, 0.875, 0.9375, "chest_lid"),
                (0.4375, 0.50, 0.9375, 0.5625, 0.75, 1, "latch"))
    if material == "lectern":
        return ((0, 0, 0, 1, 0.125, 1, "spruce"),
                (0.25, 0.125, 0.25, 0.75, 0.75, 0.75, material),
                (0, 0.75, 0, 1, 1, 1, material))
    return ((0, 0, 0, 1, 0.9375 if material == "dirt_path" else 1, 1, material),)


def tomb_section(x, y, z):
    """Keep the rear strata and far walls while exposing the chamber and stair shaft."""
    if z <= 1 or x == 0:
        return True
    if z <= 6:
        return y <= (4 if x == 1 else 1 if x >= 8 else 3)
    if z <= 8 and x < 3:
        return y <= 3
    return y <= max(1, z - 8) + (x <= 3)


def classroom_section(x, y, z):
    return y == 0 or (y < 5 and x < 11 and z < 10)


def player_marker(x, y, z):
    """A 1.8-block-tall scale figure. Its boxes never enter the NBT."""
    return (
        (x - 0.49, y - 0.2, z - 0.42, x + 0.49, y, z + 0.42, "marker_base"),
        (x - 0.25, y, z - 0.14, x - 0.02, y + 0.14, z + 0.18, "marker_shoes"),
        (x + 0.02, y, z - 0.14, x + 0.25, y + 0.14, z + 0.18, "marker_shoes"),
        (x - 0.25, y + 0.14, z - 0.14, x - 0.02, y + 0.69, z + 0.14, "marker_legs"),
        (x + 0.02, y + 0.14, z - 0.14, x + 0.25, y + 0.69, z + 0.14, "marker_legs"),
        (x - 0.27, y + 0.69, z - 0.15, x + 0.27, y + 1.30, z + 0.15, "marker_shirt"),
        (x - 0.42, y + 0.98, z - 0.14, x + 0.42, y + 1.30, z + 0.14, "marker_shirt"),
        (x - 0.42, y + 0.68, z - 0.14, x - 0.27, y + 0.98, z + 0.14, "marker_skin"),
        (x + 0.27, y + 0.68, z - 0.14, x + 0.42, y + 0.98, z + 0.14, "marker_skin"),
        (x - 0.24, y + 1.30, z - 0.24, x + 0.24, y + 1.70, z + 0.24, "marker_skin"),
        (x - 0.25, y + 1.70, z - 0.25, x + 0.25, y + 1.80, z + 0.25, "marker_hair"),
    )


ROOT_HALF = sqrt(0.5)


def project(x, y, z):
    return (x - z) * ROOT_HALF, (x + z) * 0.5 - y * ROOT_HALF


def render_view(template, viewport, cutaway=None, marker=None):
    width, height = viewport
    voxels = []
    for (x, y, z), ((block_id, properties), _) in template._blocks.items():
        material = block_id.removeprefix("minecraft:")
        if material == "air" or (cutaway and not cutaway(x, y, z)):
            continue
        for x0, y0, z0, x1, y1, z1, color in block_boxes(material, dict(properties)):
            voxels.append((x + x0, y + y0, z + z0, x + x1, y + y1, z + z1, color))
    if marker:
        voxels.extend(player_marker(*marker))

    # Fit the projected geometry, including the scale figure, inside its panel.
    points = [project(x, y, z) for x0, y0, z0, x1, y1, z1, _ in voxels
              for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    left, top = map(min, zip(*points))
    right, bottom = map(max, zip(*points))
    scale = min((width - 22) / (right - left), (height - 16) / (bottom - top))
    cx, cy = (left + right) / 2, (top + bottom) / 2
    oversample = 2

    def point(vertex):
        u, v = project(*vertex)
        return (round((width / 2 + (u - cx) * scale) * oversample),
                round((height / 2 + (v - cy) * scale) * oversample))

    image = Image.new("RGB", (width * oversample, height * oversample), "#fcfaf4")
    draw = ImageDraw.Draw(image, "RGBA")
    palette = {name: ImageColor.getrgb(hex_color) for name, hex_color in PREVIEW_COLORS.items()}
    voxels.sort(key=lambda box: (box[0] + box[3] + box[2] + box[5]) * 0.5
                + (box[1] + box[4]) * ROOT_HALF)
    for x0, y0, z0, x1, y1, z1, material in voxels:
        faces = (
            (0.82, ((x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (x1, y0, z0))),
            (0.93, ((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1))),
            (1.07, ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))),
        )
        rgb = palette[material]
        variation = (int(x0 * 29 + y0 * 17 + z0 * 41) % 7 - 3) * 0.006
        alpha = 200 if material == "glass_pane" else 255
        for light, vertices in faces:
            polygon = [point(vertex) for vertex in vertices]
            fill = tuple(min(255, round(value * (light + variation))) for value in rgb)
            edge = tuple(round(value * 0.94) for value in fill)
            draw.polygon(polygon, fill=(*fill, alpha))
            draw.line((*polygon, polygon[0]), fill=(*edge, alpha), width=1)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def preview_font(size, *, bold=False):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for path in (fonts / ("msyhbd.ttc" if bold else "msyh.ttc"),
                 "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc", "PingFang.ttc"):
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render_contact_sheet(templates):
    sheet = Image.new("RGB", (2048, 1616), "#eeece2")
    draw = ImageDraw.Draw(sheet)
    ink, muted = "#263e38", "#586861"
    draw.text((56, 32), "地域黑第三轮 · 结构模板", font=preview_font(48, bold=True), fill=ink)
    draw.text((58, 102), "Minecraft 26.3    /    45° 俯视    /    玩家标尺 1.8 格高",
              font=preview_font(22), fill=muted)
    title_font = preview_font(32, bold=True)
    dimension_font = preview_font(22)
    caption_font = preview_font(18)
    for i, (name, title, requirement, template) in enumerate(templates):
        x, y = 56 + i % 2 * 980, 154 + i // 2 * 474
        draw.rounded_rectangle((x, y, x + 956, y + 452), radius=18, fill="#fcfaf4",
                               outline="#d6d8ca", width=2)
        draw.text((x + 28, y + 18), title, font=title_font, fill=ink)
        dimensions = " × ".join(map(str, template.size))
        draw.text((x + 927, y + 40), f"{requirement}   /   {dimensions} 格",
                  font=dimension_font, fill=muted, anchor="rm")
        draw.line((x + 28, y + 72, x + 928, y + 72), fill="#e1e1d5", width=1)

        marker = (template.size[0] + 0.32, 1, template.size[2] - 1.9)
        if name == "nanning_project_house":
            for offset, cutaway, label in ((32, None, "民房外观"), (484, classroom_section, "室内剖视")):
                view = render_view(template, (440, 326), cutaway, None if cutaway else marker)
                sheet.paste(view, (x + offset, y + 78))
                draw.text((x + offset + 220, y + 423), label, font=caption_font, fill=muted, anchor="mm")
        elif name == "han_tomb":
            view = render_view(template, (892, 326), tomb_section, (0.55, 8, 3.0))
            sheet.paste(view, (x + 32, y + 78))
            draw.text((x + 478, y + 423), "地下剖视 · 局部移除覆土",
                      font=caption_font, fill=muted, anchor="mm")
        else:
            view = render_view(template, (892, 359), marker=marker)
            sheet.paste(view, (x + 32, y + 79))

    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    templates = []
    for build, title, requirement in SPECS:
        name = build.__name__
        template = build()
        template.write(OUTPUT / f"{name}.nbt")
        templates.append((name, title, requirement, template))
    render_contact_sheet(templates)


if __name__ == "__main__":
    main()
