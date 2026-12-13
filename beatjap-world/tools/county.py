"""A four-gate county with fixed street frontages and one optional repair shop."""

from humor_v3_structures import Structure


def tree(b, x, z, leaves):
    for y, radius in ((4, 2), (5, 2), (6, 1)):
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if abs(dx) + abs(dz) <= radius + 1:
                    b.put(x + dx, y, z + dz, leaves, persistent="true", waterlogged="false")
    b.box((x, 1, z), (x, 4, z), "oak_log", axis="y")


def county_walls(*, arsenal=False):
    # The children need eight layers inside the parent, the curtain wall only four above grade.
    b = Structure((96, 8, 96))
    b.box((0, 0, 0), (95, 0, 95), "cobblestone")
    b.box((0, 1, 0), (95, 4, 95), "air")
    for x in (0, 95):
        for a, end in ((0, 45), (50, 95)):
            b.box((x, 1, a), (x, 4, end), "stone_bricks")
            b.box((a, 1, x), (end, 4, x), "stone_bricks")
        for a in (45, 50):
            b.box((x, 1, a), (x, 4, a), "polished_deepslate")
            b.box((a, 1, x), (a, 4, x), "polished_deepslate")
        b.box((x, 5, 44), (x, 5, 51), "dark_oak_planks")
        b.box((44, 5, x), (51, 5, x), "dark_oak_planks")
        b.box((x, 6, 43), (x, 6, 52), "deepslate_tile_slab", type="bottom", waterlogged="false")
        b.box((43, 6, x), (52, 6, x), "deepslate_tile_slab", type="bottom", waterlogged="false")

    # Three-wide lanes between frontages lead to the open back courts.
    for a in (4, 67):
        for z in (4, 67):
            b.box((a, 0, z), (a + 24, 0, z + 24), "grass_block")
            for dx, dz in ((5, 6), (18, 4), (7, 19), (20, 16)):
                tree(b, a + dx, z + dz, "azalea_leaves")
    for a in (15, 29, 64, 78):
        b.box((1, 0, a), (94, 0, a + 2), "packed_mud")
        b.box((a, 0, 1), (a + 2, 0, 94), "packed_mud")
    b.box((44, 0, 1), (51, 0, 94), "stone_bricks")
    b.box((1, 0, 44), (94, 0, 51), "stone_bricks")
    b.box((46, 0, 0), (49, 0, 95), "polished_andesite")
    b.box((0, 0, 46), (95, 0, 49), "polished_andesite")
    for side in (44, 51):
        for a in (2, 14, 28, 42, 53, 67, 81, 93):
            for x, z in ((side, a), (a, side)):
                b.put(x, 1, z, "polished_deepslate")
                b.box((x, 2, z), (x, 3, z), "spruce_fence")
                b.put(x, 4, z, "lantern", hanging="false", waterlogged="false")

    def lot(x, z, direction, kind):
        target = "arsenal/county" if kind == "arsenal" else "county/" + kind
        pool = "arsenal/county" if kind == "arsenal" else "county/houses"
        b.jigsaw((x, 1, z), direction + "_up", name="beatjap_world:county/lot",
                 target="beatjap_world:" + target, pool="beatjap_world:" + pool)

    lot(44, 37, "west", "teahouse")
    lot(51, 37, "east", "pawnshop")
    lot(44, 58, "west", "arsenal" if arsenal else "garden")
    lot(51, 58, "east", "court")
    for a in (23, 72):
        lot(44, a, "west", "house")
        lot(51, a, "east", "court")
        lot(a, 44, "north", "court")
        lot(a, 51, "south", "house")
    lot(44, 9, "west", "drum_tower")
    for x, z, direction in ((86, 44, "north"), (51, 86, "east"), (9, 51, "south")):
        lot(x, z, direction, "garden")
    return b


def plot(kind):
    b = Structure((11, 8, 11))
    b.box((0, 0, 0), (10, 0, 10), "packed_mud")
    b.box((0, 1, 0), (10, 7, 10), "air")
    b.box((4, 0, 5), (6, 0, 10), "stone_bricks")
    b.jigsaw((5, 1, 10), "south_up", name="beatjap_world:county/" + kind)
    for edge, post in ((0, 3), (10, 7)):
        b.box((edge, 1, 0), (edge, 1, 10), "mud_bricks")
        b.box((min(edge, post), 1, 10), (max(edge, post), 1, 10), "tuff_bricks")
        b.box((post, 1, 10), (post, 2, 10), "stripped_spruce_log", axis="y")
        b.put(post, 3, 10, "lantern", hanging="false", waterlogged="false")
    return b


def garden():
    b = plot("garden")
    b.box((0, 1, 0), (10, 1, 0), "mud_bricks")
    b.box((1, 0, 1), (9, 0, 4), "moss_block")
    tree(b, 3, 3, "flowering_azalea_leaves")
    for x in (6, 7, 8):
        b.stair(x, 1, 4, "spruce_stairs", "north")
    for x, z in ((2, 6), (8, 8), (7, 2)):
        b.put(x, 1, z, "flowering_azalea")
    return b


def county_house(*, court=False):
    b = plot("court" if court else "house")
    wall = "smooth_sandstone" if court else "mud_bricks"
    tiles = "deepslate_tile" if court else "spruce"
    b.box((1, 0, 1), (9, 0, 6), "spruce_planks")
    b.shell((1, 1, 1), (9, 1, 6), "tuff_bricks")
    b.shell((1, 2, 1), (9, 3, 6), wall)
    for z in (1, 6):
        b.box((1, 3, z), (9, 3, z), "spruce_log", axis="x")
        for x in (1, 4, 6, 9):
            b.box((x, 1, z), (x, 2, z), "stripped_spruce_log", axis="y")
        for x in (2, 3, 7, 8):
            b.pane(x, 2, z, "east", "west")
    for x in (1, 9):
        b.box((x, 4, 2), (x, 4, 5), wall)
        b.box((x, 5, 3), (x, 5, 4), wall)
    for x in range(11):
        for z in (0, 7):
            b.put(x, 4, z, tiles + "_slab", type="bottom", waterlogged="false")
        for i in range(3):
            b.stair(x, 4 + i, 1 + i, tiles + "_stairs", "south")
            b.stair(x, 4 + i, 6 - i, tiles + "_stairs", "north")
    b.box((2, 4, 4), (8, 4, 4), "spruce_log", axis="x")
    b.put(5, 3, 4, "lantern", hanging="true", waterlogged="false")
    for y, half in ((1, "lower"), (2, "upper")):
        b.put(5, y, 6, "spruce_door", facing="south", half=half, hinge="left", open="false", powered="false")
    for x in ((3, 7) if court else (3,)):
        for z, part in ((2, "head"), (3, "foot")):
            b.put(x, 1, z, "blue_bed" if court else "red_bed", facing="north", part=part, occupied="false")
    if court:
        b.box((7, 0, 7), (9, 0, 9), "moss_block")
        b.put(8, 1, 8, "flowering_azalea")
        b.stair(2, 1, 7, "spruce_stairs", "north")
    else:
        b.box((7, 1, 7), (8, 1, 8), "hay_block", axis="y")
        b.put(8, 2, 7, "hay_block", axis="x")
        b.box((7, 1, 2), (8, 1, 2), "bookshelf")
    b.entity((5, 1, 5), {"id": "minecraft:villager", "Age": 0})
    return b
