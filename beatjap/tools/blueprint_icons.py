"""Generate BeatJap's F5 item art and language fragment.

Run python -I beatjap/tools/blueprint_icons.py --preview from the worktree.
"""

import argparse
import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from textwrap import wrap
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


WORKTREE = Path(__file__).resolve().parents[2]
ASSETS = WORKTREE / "beatjap/src/main/resources/assets/beatjap"
CLIENT_JAR = (
    Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
)

# Each stamp uses a rim, a middle tone and a lit upper-left pixel.
FACTIONS = {
    "nationalist": ("Nationalist", "#293d62", "#5275ab", "#8eadd1"),
    "communist": ("Communist", "#6e3031", "#b64b45", "#e18475"),
    "japanese": ("Japanese", "#75502a", "#b48a48", "#e0bb74"),
    "collaborationist": ("Collaborationist", "#3e5148", "#6b8271", "#a4b19a"),
    "general": ("General", "#777064", "#eee8db", "#fffdf3"),
}

# Hand-placed pixels keep the paper grain and ink shapes fixed across runs.
# A period leaves the previous layer visible.
PAPER_COLORS = {
    "O": "#776345",
    "S": "#9c8057",
    "M": "#c6a879",
    "P": "#f3e2b7",
    "H": "#fcf1ce",
    "F": "#dfc796",
}
PAPER = (
    "................",
    "...OOOOOOOOOO...",
    ".OOHHHHHHHHHSOO.",
    ".OSPPPPPPPPPMSO.",
    "..OMFFFFFFFFFO..",
    "..OHPHPPPHPPFO..",
    "..OHPPPPPPPPFO..",
    "..OPPPPPPPPPFO..",
    "..OPPPPPPPPPFO..",
    "..OPPPPPPPPPFO..",
    "..OPPPPPPPPFFO..",
    "..OPPPPPPPPFFO..",
    ".OSFHHHHPPFFFO..",
    ".OMPFFFFFFFFMO..",
    "..OOOOOOOOOOO...",
    "................",
)
INK = {"#": "#484b43", "+": "#7e7e68", "r": "#a6443d", "~": "#638190"}
STAMP = (".oo.", "ohmo", "ommo", ".oo.")


@dataclass(frozen=True)
class Blueprint:
    number: int
    structure_id: str
    faction: str
    chinese: str
    english: str
    silhouette: tuple[str, ...]

    @property
    def item_id(self):
        return f"blueprint_{self.structure_id}"


# 10 x 8 vignettes. Keep contour, openings and heavy lines in the darker ink.
BLUEPRINTS = (
    Blueprint(1, "concrete_machine_gun_pillbox", "nationalist",
              "国军钢筋混凝土机枪堡", "Concrete MG Pillbox", (
        "..++++++..",
        ".########.",
        "##++++++##",
        "#+######+#",
        "#.#....#.#",
        "#+######+#",
        ".########.",
        "..++++++..",
    )),
    Blueprint(2, "sandbag_machine_gun_shelter", "nationalist",
              "国军沙袋机枪掩体", "Sandbag MG Shelter", (
        "..........",
        "..........",
        ".########.",
        "##+####+##",
        ".#+....+#.",
        ".##....##.",
        "###+..+###",
        "+#+#..#+#+",
    )),
    Blueprint(3, "communication_trench", "communist",
              "交通战壕段", "Communication Trench", (
        "......+++.",
        "......+##+",
        "...+++###+",
        "..+####+..",
        "..+##+++..",
        "..+##.....",
        ".+##+.....",
        "+##+......",
    )),
    Blueprint(4, "barbed_wire_barrier", "general",
              "铁丝网阻绝带", "Barbed-Wire Barrier", (
        "..........",
        ".#...#..#.",
        ".#+.+#.+#.",
        "##########",
        ".##+###+#.",
        "##+##++###",
        ".#...#..#.",
        "..........",
    )),
    Blueprint(5, "semicircular_sandbag_position", "general",
              "沙袋半圆阵地", "Semicircular Sandbag Position", (
        "..........",
        "...####...",
        ".##++++##.",
        ".#+....+#.",
        "##......##",
        "##......##",
        ".##....##.",
        "..+....+..",
    )),
    Blueprint(6, "concealed_tunnel_entrance", "communist",
              "伪装地道入口", "Concealed Tunnel Entrance", (
        "...####...",
        "..#+..+#..",
        "..######..",
        ".+######+.",
        "...#++#...",
        "...#..#...",
        "...#++#...",
        "...#..#...",
    )),
    Blueprint(7, "guerrilla_hidden_observation_post", "communist",
              "游击队暗哨", "Concealed Guerrilla Sentry Post", (
        "..........",
        ".....++...",
        "..+.++#+..",
        ".+##+###+.",
        ".########.",
        "###....###",
        "#++####++#",
        "..........",
    )),
    Blueprint(8, "brick_blockhouse_tower", "japanese",
              "日军砖石炮楼", "Brick Blockhouse Tower", (
        "..##.#.#..",
        "..######..",
        "..##.###..",
        "..######..",
        ".####.###.",
        ".########.",
        ".##+..+##.",
        ".##+..+##.",
    )),
    Blueprint(9, "log_heavy_machine_gun_bunker", "japanese",
              "日军重机枪土木堡", "Log Heavy Machine Gun Bunker", (
        "..........",
        "...++++...",
        ".++####++.",
        "++########",
        "#+#+##+#+#",
        "###....###",
        "##########",
        "+#++++++#+",
    )),
    Blueprint(10, "mortar_position", "nationalist",
              "迫击炮阵地", "Mortar Position", (
        ".......#..",
        "...++.#...",
        ".++..#.+..",
        ".+..#..++.",
        "#...#+...#",
        "##..##..##",
        ".########.",
        "..++++++..",
    )),
    Blueprint(11, "anti_tank_ditch", "nationalist",
              "反坦克壕段", "Anti-Tank Ditch", (
        "..........",
        ".......#.#",
        "##......#.",
        ".##....###",
        "..#+...##.",
        "..##..##..",
        "...####...",
        "....++....",
    )),
    Blueprint(12, "division_field_headquarters", "nationalist",
              "师部野战指挥所", "Division Field Headquarters", (
        "..........",
        "..####....",
        "..#+++##..",
        ".##+++#.#.",
        ".#++++#..#",
        "##+++#+..#",
        ".#####+..#",
        "+########+",
    )),
    Blueprint(13, "field_aid_station", "nationalist",
              "野战救护站", "Field Aid Station", (
        "..........",
        "....##....",
        "...#HH#...",
        "..#HHrH#..",
        ".#HHrrrH#.",
        "##HHHrHH##",
        ".#HHHHHH#.",
        "##########",
    )),
    Blueprint(14, "wooden_watchtower", "japanese",
              "日军木瞭望塔", "Wooden Watchtower", (
        "....##....",
        "..######..",
        "...#+.#...",
        "..######..",
        "...#..#...",
        "...#+.#...",
        "..#..+.#..",
        "..#....#..",
    )),
    Blueprint(15, "road_checkpoint", "japanese",
              "日军公路检问所", "Road Checkpoint", (
        "....#.....",
        "...+......",
        "..#...###.",
        ".+...#####",
        "##...#..#.",
        ".#...####.",
        ".#...#..#.",
        ".#...####.",
    )),
    Blueprint(16, "field_ammunition_depot", "general",
              "野战弹药库", "Field Ammunition Depot", (
        "..........",
        "...++++...",
        "..######..",
        ".##++++##.",
        ".##.++.##.",
        "###.++.###",
        "#+#.++.#+#",
        "##########",
    )),
    Blueprint(17, "guerrilla_workshop", "communist",
              "游击队兵工棚", "Guerrilla Workshop", (
        "..........",
        "...####...",
        "..#+##+#..",
        ".###+##+#.",
        "##########",
        ".#.####.#.",
        ".#..##..#.",
        ".#.####.#.",
    )),
    Blueprint(18, "field_radio_shelter", "japanese",
              "日军野战电台掩蔽部", "Field Radio Shelter", (
        ".....#....",
        "...#####..",
        ".....#....",
        ".....#....",
        ".########.",
        ".#++++++#.",
        "###....###",
        "###....###",
    )),
    Blueprint(19, "palisade_sentry_post", "collaborationist",
              "伪军木栅栏哨卡", "Palisade Sentry Post", (
        ".##.......",
        "####......",
        ".#.#......",
        "####.#.#.#",
        ".#+#.#####",
        ".#.#.#.#.#",
        ".#########",
        ".#.#.#.#.#",
    )),
    Blueprint(20, "pontoon_bridge_segment", "general",
              "工兵浮桥段", "Pontoon Bridge Segment", (
        ".......#..",
        "..#..#.#+#",
        "..#+##+#+#",
        ".+########",
        "#########.",
        ".#+.#+.#+.",
        "..~~..~~..",
        "~....~~..~",
    )),
)

REFERENCES = (
    ("map", "Map"),
    ("book", "Book"),
    ("paper", "Paper"),
    ("field_masoned_banner_pattern", "Banner Pattern"),
)


def paint_pixels(image, rows, palette, origin=(0, 0)):
    left, top = origin
    pixels = {symbol: ImageColor.getcolor(color, "RGBA") for symbol, color in palette.items()}
    for y, row in enumerate(rows, top):
        for x, pixel in enumerate(row, left):
            if pixel != ".":
                image.putpixel((x, y), pixels[pixel])


def draw_blueprint(blueprint):
    image = Image.new("RGBA", (16, 16))
    paint_pixels(image, PAPER, PAPER_COLORS)
    paint_pixels(image, blueprint.silhouette, INK | {"H": PAPER_COLORS["H"]}, (3, 4))
    _, rim, middle, highlight = FACTIONS[blueprint.faction]
    paint_pixels(image, STAMP, {"o": rim, "m": middle, "h": highlight}, (11, 12))
    return image


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def build_assets(icons):
    textures = ASSETS / "textures/item"
    textures.mkdir(parents=True, exist_ok=True)
    languages = {"zh_cn": {}, "en_us": {}}
    for blueprint, icon in icons:
        name = blueprint.item_id
        resource = f"beatjap:item/{name}"
        icon.save(textures / f"{name}.png")
        write_json(ASSETS / "items" / f"{name}.json", {
            "model": {"type": "minecraft:model", "model": resource},
        })
        write_json(ASSETS / "models/item" / f"{name}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": resource},
        })
        key = f"item.beatjap.{name}"
        languages["zh_cn"][key] = f"{blueprint.chinese}图纸"
        languages["en_us"][key] = f"{blueprint.english} Blueprint"
    write_json(WORKTREE / "_lang_fragment.json", languages)


def load_references(jar_path):
    with ZipFile(jar_path) as jar:
        for item_id, title in REFERENCES:
            data = jar.read(f"assets/minecraft/textures/item/{item_id}.png")
            with Image.open(BytesIO(data)) as source:
                yield title, source.convert("RGBA")


def build_preview(icons, jar_path):
    groups = [
        (label, rim, [(f"A{spec.number}", spec.english, icon)
                      for spec, icon in icons if spec.faction == faction])
        for faction, (label, rim, _, _) in FACTIONS.items()
    ]
    groups.append(("Vanilla 26.3", "#665c55", [
        ("", label, icon) for label, icon in load_references(jar_path)
    ]))

    column = 134
    group_gap = 16
    x = 60
    width = x + sum(len(items) * column + group_gap for _, _, items in groups)
    board = Image.new("RGB", (width, 292), "#ebe7df")
    draw = ImageDraw.Draw(board)
    heading = ImageFont.load_default(size=17)
    label_font = ImageFont.load_default(size=13)
    ink = "#37342e"
    slot = "#c9c6bf"
    draw.text((29, 65), "1x", fill=ink, font=heading, anchor="mm")
    draw.text((29, 146), "8x", fill=ink, font=heading, anchor="mm")

    for group, color, items in groups:
        right = x + len(items) * column - 5
        draw.text((x, 16), group, fill=color, font=heading)
        draw.line((x, 42, right, 42), fill=color, width=2)
        for index, (number, label, icon) in enumerate(items):
            left = x + index * column
            center = left + column // 2
            draw.rectangle((center - 13, 52, center + 12, 77), fill=slot)
            draw.rectangle((center - 65, 84, center + 64, 213), fill=slot)
            board.paste(icon, (center - 8, 57), icon)
            large = icon.resize((128, 128), Image.Resampling.NEAREST)
            board.paste(large, (center - 64, 85), large)
            draw.text((center, 226), number, fill=color, font=heading, anchor="mt")
            for line, words in enumerate(wrap(label, width=17)):
                draw.text((center, 245 + 15 * line), words,
                          fill=ink, font=label_font, anchor="mt")
        x += len(items) * column + group_gap

    output = WORKTREE / "_preview/gap_f5.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    board.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="make the comparison sheet")
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="path to a local Minecraft 26.3 client jar")
    args = parser.parse_args()

    icons = [(blueprint, draw_blueprint(blueprint)) for blueprint in BLUEPRINTS]
    build_assets(icons)
    if args.preview:
        build_preview(icons, args.client_jar)


if __name__ == "__main__":
    main()
