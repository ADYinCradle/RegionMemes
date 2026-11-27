"""Rebuild the rack's block models and 16×16 food sprites. Run with Python and Pillow."""
import json
from pathlib import Path

from PIL import Image


ASSETS = Path(__file__).resolve().parents[1] / "region-meme/common/src/main/resources/assets/regional_memes"


def cuboid(start, end, texture):
    return {"from": start, "to": end, "faces": {
        side: {"texture": "#" + texture} for side in ("down", "up", "north", "south", "west", "east")
    }}


def model(name, textures, boxes=(), parent="minecraft:block/block"):
    data = {"parent": parent, "textures": textures}
    if boxes:
        data["elements"] = [cuboid(*box) for box in boxes]
    path = ASSETS / "models/block" / (name + ".json")
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def sprite(name, rows, colors):
    assert len(rows) == 16 and all(len(row) == 16 for row in rows)
    image = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        for x, color in enumerate(row):
            if color != ".":
                image.putpixel((x, y), tuple(bytes.fromhex(colors[color])) + (255,))
    image.save(ASSETS / "textures/item" / (name + ".png"))


def main():
    model("drying_rack", {"particle": "#wood", "wood": "minecraft:block/stripped_spruce_log",
                          "beam": "minecraft:block/spruce_planks", "binding": "minecraft:block/stripped_oak_log"}, [
        ([2, 0, 3], [4, 2, 13], "beam"), ([12, 0, 3], [14, 2, 13], "beam"),
        ([2, 2, 7], [4, 13, 9], "wood"), ([12, 2, 7], [14, 13, 9], "wood"),
        ([1, 13, 6], [15, 15, 10], "beam"),
        ([2.25, 12.75, 5.75], [3.75, 15.25, 10.25], "binding"),
        ([12.25, 12.75, 5.75], [13.75, 15.25, 10.25], "binding"),
    ])
    cord = ([7.5, 11, 7.5], [8.5, 13, 8.5], "cord")
    model("hanging_fish", {"particle": "#skin", "cord": "minecraft:block/stripped_oak_log", "skin": "minecraft:block/cyan_terracotta",
                           "fin": "minecraft:block/gray_terracotta", "eye": "minecraft:block/black_concrete"}, [
        cord, ([5.5, 10.5, 7.5], [10.5, 11.5, 8.5], "fin"), ([7, 9, 7.5], [9, 10.5, 8.5], "skin"),
        ([6, 4, 7], [10, 9, 9], "skin"), ([6.5, 3, 7.25], [9.5, 4, 8.75], "skin"),
        ([5, 6, 7.5], [6, 8, 8.5], "fin"), ([8.25, 4, 6.875], [9.25, 5, 9.125], "eye"),
    ])
    model("hanging_stinky_fish", {"skin": "minecraft:block/green_terracotta", "fin": "minecraft:block/brown_terracotta"},
          parent="regional_memes:block/hanging_fish")
    model("hanging_meat", {"particle": "#lean", "cord": "minecraft:block/stripped_oak_log", "lean": "minecraft:block/red_terracotta",
                           "fat": "minecraft:block/white_terracotta", "rind": "minecraft:block/pink_terracotta"}, [
        cord, ([6, 9, 7], [10, 11, 9], "rind"), ([5, 5, 6.75], [10, 9, 9.25], "lean"),
        ([5, 4, 6.75], [10, 5, 9.25], "fat"), ([5, 3, 7], [9, 4, 9], "lean"),
        ([9, 6, 6.625], [10, 8, 9.375], "fat"),
    ])
    model("hanging_cured_meat", {"lean": "minecraft:block/brown_terracotta", "rind": "minecraft:block/black_terracotta",
                                 "fat": "minecraft:block/stripped_birch_log"}, parent="regional_memes:block/hanging_meat")

    sprite("stinky_fish", [
        "................", ".....w....w.....", "....v......v....", ".....w....w.....",
        "..........dd....", "........ddbgdd..", "...d...dbbaaghd.", "..dbd.dbaagghkd.",
        "..dabdbaagghhhdd", "...dbagxghgxhd..", "..dbd.baaggbd...", "..dd...dbbbd....",
        "......dbdd......", "......dd........", "................", "................",
    ], {"d": "3e3b2c", "b": "82724b", "a": "96945e", "g": "b9af76", "h": "dbcd9a",
        "k": "25291b", "x": "645d3a", "v": "8b9b60", "w": "a8b17c"})
    sprite("cured_meat", [
        "................", ".........ddddd..", "........drroosd.", ".......drootfsd.",
        "......drrtfsssd.", ".....drotfssrsd.", "....drrtfssrosd.", "...drootfsrosd..",
        "..drrotfsrrsd...", ".drrotfsrosd....", ".drotfssrsd.....", ".dttfssrsd......",
        "..dfssrsd.......", "...dssd.........", "....dd..........", "................",
    ], {"d": "442923", "s": "733d31", "r": "a95138", "o": "c97b50", "t": "dfa771", "f": "f3d4a3"})


if __name__ == "__main__":
    main()
