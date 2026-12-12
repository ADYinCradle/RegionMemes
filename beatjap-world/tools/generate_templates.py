"""Regenerate the village, town, and city templates."""

from pathlib import Path
from random import Random
import sys

# Isolated Python does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_nbt import Template
from rural import rural_plaza, rural_road, courtyard
from county import county_walls, county_house, garden


OUTPUT = Path(__file__).resolve().parents[1] / "src/main/resources/data/beatjap_world/structure"
SEED = 5023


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
        "rural/loom_road": rural_road(weaver=True),
        "rural/house": courtyard(),
        "rural/weaver": courtyard(weaver=True),
        "county/walls": county_walls(),
        "county/house": county_house(),
        "county/court": county_house(court=True),
        "county/garden": garden(),
        "city/block": city_block(),
    }
    for name, template in templates.items():
        template.write(OUTPUT / f"{name}.nbt")


if __name__ == "__main__":
    main()
