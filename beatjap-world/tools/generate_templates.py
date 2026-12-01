"""Regenerate the placeholder village, town, and city templates."""

from pathlib import Path
from random import Random
import sys

# Isolated Python does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_nbt import Template


OUTPUT = Path(__file__).resolve().parents[1] / "src/main/resources/data/beatjap_world/structure"
SEED = 5023


def rural_plaza(rng, *, large=False):
    size = 13 if large else 9
    center = size // 2
    plaza = Template((size, 2, size))
    for x in range(size):
        for z in range(size):
            paving = "minecraft:gravel" if rng.randrange(4) == 0 else "minecraft:cobblestone"
            plaza.block((x, 0, z), paving)
    plaza.block((center, 0, center), "minecraft:polished_andesite")
    plaza.jigsaw((size - 1, 1, center), "east_up", name="beatjap_world:rural/plaza",
                 target="beatjap_world:rural/road", pool="beatjap_world:rural/roads",
                 final_state="minecraft:structure_void")
    if large:
        plaza.jigsaw((0, 1, center), "west_up", name="beatjap_world:rural/plaza",
                     target="beatjap_world:rural/road", pool="beatjap_world:rural/roads",
                     final_state="minecraft:structure_void")
        plaza.jigsaw((center, 1, 0), "north_up", name="beatjap_world:rural/plaza",
                     target="beatjap_world:arsenal/village", pool="beatjap_world:arsenal/village")
    return plaza


def rural_road():
    road = Template((8, 2, 3))
    for x in range(8):
        for z in range(3):
            road.block((x, 0, z), "minecraft:dirt_path")
    road.jigsaw((0, 1, 1), "west_up", name="beatjap_world:rural/road",
                final_state="minecraft:structure_void")
    road.jigsaw((7, 1, 1), "east_up", name="beatjap_world:rural/road_end",
                target="beatjap_world:rural/house", pool="beatjap_world:rural/houses",
                final_state="minecraft:structure_void")
    return road


def house(entrance, walls, roof):
    home = Template((5, 4, 5))
    for x in range(5):
        for z in range(5):
            home.block((x, 0, z), walls)
            home.block((x, 3, z), roof)
            for y in (1, 2):
                border = x in (0, 4) or z in (0, 4)
                doorway = x == 0 and z == 2
                home.block((x, y, z), walls if border and not doorway else "minecraft:air")
    home.jigsaw((0, 1, 2), "west_up", name=entrance)
    return home


def county_walls(*, arsenal=False):
    # An interior jigsaw piece must fit inside the parent bounding box.
    walls = Template((96, 8 if arsenal else 5, 96))
    for x in range(96):
        for z in range(96):
            walls.block((x, 0, z), "minecraft:cobblestone")
            if x not in (0, 95) and z not in (0, 95):
                continue
            gate = 46 <= x <= 49 or 46 <= z <= 49
            for y in range(1, 5):
                walls.block((x, y, z), "minecraft:air" if gate else "minecraft:stone_bricks")
    for x, z in ((35, 36), (35, 59), (55, 36), (55, 59)):
        walls.jigsaw((x, 1, z), "east_up", name="beatjap_world:county/lot",
                     target="beatjap_world:county/house", pool="beatjap_world:county/houses")
    if arsenal:
        walls.jigsaw((44, 1, 47), "east_up", name="beatjap_world:county/lot",
                     target="beatjap_world:arsenal/county", pool="beatjap_world:arsenal/county")
    return walls


def city_block():
    street = Template((32, 2, 32))
    for x in range(32):
        for z in range(32):
            paving = "minecraft:smooth_stone" if 14 <= x <= 17 or 14 <= z <= 17 else "minecraft:stone_bricks"
            street.block((x, 0, z), paving)
    for x in (15, 16):
        for z in (15, 16):
            street.block((x, 1, z), "minecraft:bricks")

    # Rotate the midpoint choice with the block. Adjacent streets overlap across the one-block offset.
    for x, z, facing in ((15, 0, "north"), (31, 15, "east"), (16, 31, "south"), (0, 16, "west")):
        street.jigsaw((x, 1, z), f"{facing}_up", name="beatjap_world:city/street",
                      target="beatjap_world:city/street", pool="beatjap_world:city/blocks",
                      final_state="minecraft:structure_void")
    return street


def main():
    templates = {
        "rural/plaza": rural_plaza(Random(SEED)),
        "rural/road": rural_road(),
        "rural/house": house("beatjap_world:rural/house", "minecraft:oak_planks", "minecraft:bricks"),
        "county/walls": county_walls(),
        "county/house": house("beatjap_world:county/house", "minecraft:spruce_planks", "minecraft:dark_oak_planks"),
        "city/block": city_block(),
    }
    for name, template in templates.items():
        template.write(OUTPUT / f"{name}.nbt")


if __name__ == "__main__":
    main()
