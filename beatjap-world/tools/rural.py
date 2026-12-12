"""Threshing floor and south-facing homesteads linked by terrain-matching paths."""

from humor_v3_structures import Structure


def rural_plaza(rng, *, large=False):
    c = 6 if large else 4
    end = 2 * c
    plaza = Structure((end + 1, 5, end + 1))
    plaza.box((0, 0, 0), (end, 0, end), "cobblestone")
    plaza.box((1, 0, 1), (end - 1, 0, end - 1), "packed_mud")
    plaza.box((0, 1, 0), (end, 4, end), "air")
    plaza.box((0, 0, c - 1), (end, 0, c + 1), "dirt_path")
    plaza.box((c - 1, 0, 0), (c + 1, 0, end), "dirt_path")
    plaza.box((c - 2, 0, c - 2), (c + 2, 0, c + 2), "packed_mud")

    # Bell frame and sheaves stay clear of the four approaches.
    for x in (0, 2):
        plaza.box((x, 1, 1), (x, 2, 1), "stripped_spruce_log", axis="y")
    plaza.box((0, 3, 1), (2, 3, 1), "spruce_log", axis="x")
    plaza.put(1, 2, 1, "bell", attachment="ceiling", facing="south", powered="false")
    plaza.put(0, 4, 1, "lantern", hanging="false", waterlogged="false")
    for z in (1, end - 1):
        plaza.box((end - 2, 1, z), (end - 1, 1, z), "hay_block", axis="y")
        plaza.put(end - 1, 2, z, "hay_block", axis=rng.choice(("x", "z")))

    # Named connectors guarantee both trades even when the pools are shuffled.
    for x, z, facing, road in ((0, c, "west", "road"), (c, end, "south", "road"),
                               (end, c, "east", "loom_road")):
        plaza.jigsaw((x, 1, z), facing + "_up", name="beatjap_world:rural/plaza",
                     target="beatjap_world:rural/" + road, pool="beatjap_world:rural/roads")
    if large:
        plaza.jigsaw((c, 1, 0), "north_up", name="beatjap_world:rural/plaza",
                     target="beatjap_world:arsenal/village", pool="beatjap_world:arsenal/village")
    return plaza


def rural_road(*, weaver=False):
    road = Structure((3, 4, 5))
    road.box((0, 0, 0), (2, 0, 4), "dirt_path")
    road.box((0, 1, 0), (2, 3, 4), "air")
    road.jigsaw((1, 1, 4), "south_up", name="beatjap_world:rural/loom_road" if weaver else "beatjap_world:rural/road")
    road.jigsaw((1, 1, 0), "north_up", name="beatjap_world:rural/road_end",
                target="beatjap_world:rural/weaver" if weaver else "beatjap_world:rural/house",
                pool="beatjap_world:rural/houses")
    return road


def courtyard(*, weaver=False):
    home = Structure((13, 10, 14))
    # The road samples the gate at y=3, leaving two courses of footing below the floor.
    home.box((0, 0, 0), (12, 1, 13), "cobblestone")
    home.box((0, 2, 0), (12, 2, 13), "packed_mud")
    home.box((0, 3, 0), (12, 9, 13), "air")
    home.box((1, 2, 1), (11, 2, 6), "spruce_planks")
    home.box((5, 2, 7), (7, 2, 13), "dirt_path")
    home.put(6, 2, 6, "andesite")
    home.jigsaw((6, 3, 13), "south_up", name="beatjap_world:rural/weaver" if weaver else "beatjap_world:rural/house")

    wall = "white_terracotta" if weaver else "packed_mud"
    tiles = "deepslate_tile" if weaver else "spruce"
    home.shell((1, 3, 1), (11, 3, 6), "mud_bricks")
    home.shell((1, 4, 1), (11, 5, 6), wall)
    for z in (1, 6):
        home.box((1, 5, z), (11, 5, z), "spruce_log", axis="x")
        for x in (1, 5, 7, 11):
            home.box((x, 3, z), (x, 4, z), "stripped_spruce_log", axis="y")
        for x in (3, 4, 8, 9):
            home.pane(x, 4, z, "west", "east")
    for x in (1, 11):
        home.pane(x, 4, 4, "north", "south")
        home.box((x, 6, 2), (x, 6, 5), wall)
        home.box((x, 7, 3), (x, 7, 4), wall)
    for y, half in ((3, "lower"), (4, "upper")):
        home.put(6, y, 6, "spruce_door", facing="south", half=half, hinge="left", open="false", powered="false")
    for x in range(13):
        for z in (0, 7):
            home.put(x, 6, z, tiles + "_slab", type="bottom", waterlogged="false")
        for i in range(3):
            home.stair(x, 6 + i, 1 + i, tiles + "_stairs", "south")
            home.stair(x, 6 + i, 6 - i, tiles + "_stairs", "north")
    home.box((2, 6, 4), (10, 6, 4), "spruce_log", axis="x")
    home.put(6, 5, 4, "lantern", hanging="true", waterlogged="false")
    for x in ((3, 6, 9) if weaver else (3, 9)):
        for z, part in ((2, "head"), (3, "foot")):
            home.put(x, 3, z, "blue_bed" if weaver else "red_bed", facing="north", part=part, occupied="false")

    # Capped low walls, open three-wide gate and a watered vegetable patch.
    home.box((0, 3, 0), (12, 3, 0), "mud_bricks")
    for x, post in ((0, 4), (12, 8)):
        home.box((x, 3, 0), (x, 4, 13), "mud_bricks")
        home.box((min(x, post), 3, 13), (max(x, post), 3, 13), "mud_bricks")
        home.box((min(x, post), 4, 13), (max(x, post), 4, 13), "mud_brick_slab", type="bottom", waterlogged="false")
        home.box((post, 3, 13), (post, 5 if weaver else 4, 13), "stripped_spruce_log", axis="y")
        if not weaver:
            home.put(post, 5, 13, "lantern", hanging="false", waterlogged="false")
    home.put(2, 2, 12, "cobblestone_slab", type="top", waterlogged="true")
    home.box((1, 2, 9), (3, 2, 11), "farmland", moisture="7")
    home.box((1, 3, 9), (3, 3, 11), "carrots" if weaver else "wheat", age="7")
    if weaver:
        home.box((3, 6, 13), (9, 6, 13), "spruce_log", axis="x")
        home.box((3, 7, 13), (9, 7, 13), "deepslate_tile_slab", type="bottom", waterlogged="false")
        for x in (3, 9):
            home.put(x, 5, 13, "lantern", hanging="true", waterlogged="false")
        home.put(9, 3, 9, "loom", facing="west")
        for z in (8, 11):
            home.box((11, 3, z), (11, 5, z), "spruce_log", axis="y")
            home.box((9, 5, z), (10, 5, z), "spruce_log", axis="x")
        home.box((9, 6, 8), (11, 6, 11), "blue_wool")
        home.box((8, 6, 8), (8, 6, 11), "white_wool")
    else:
        home.put(9, 3, 9, "composter", level="0")
        home.box((10, 3, 11), (11, 3, 12), "hay_block", axis="y")
        home.box((11, 4, 11), (11, 4, 12), "hay_block", axis="z")
    for x in (5, 7):
        home.entity((x, 3, 8), {"id": "minecraft:villager", "Age": 0})
    return home
