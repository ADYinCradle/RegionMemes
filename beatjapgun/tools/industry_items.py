"""Generate the 16 px industry items, language fragment, and inventory preview."""

import argparse
import json
from io import BytesIO
from pathlib import Path
from random import Random
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
WORKTREE = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjapgun"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = WORKTREE / "_preview/gi-a2-industry-items.png"
ICON_SIZE = 16

# Stepped facets of the 26.3 vanilla ingot. Each palette is ordered from
# outline and underside through the top face to the lit bevel.
INGOT_FACETS = (
    "................",
    "................",
    "..........33....",
    ".......333664...",
    "....3336777764..",
    ".33367777777764.",
    "3877777777778874",
    "3687777778887461",
    "3668778887544561",
    "3666887544446661",
    "356675444466511.",
    ".356754455111...",
    "..35652111......",
    "...3311.........",
    "................",
    "................",
)
STEEL = ("#30373e", "#465159", "#505b65", "#5a6973", "#697882", "#7d8c98", "#9baab4", "#c2cdd3")
BRASS = ("#453521", "#61492a", "#705430", "#81623a", "#927247", "#a38450", "#b59459", "#ceb380")
METAL_OUTLINE = "#293239"
METAL_SHADOW = "#3b484f"
METAL_MID = "#53636b"
METAL_FACE = "#72838d"
METAL_EDGE = "#a2b1b7"


def ingot(palette):
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    colors = {str(i): (*bytes.fromhex(color[1:]), 255) for i, color in enumerate(palette, 1)}
    for y, row in enumerate(INGOT_FACETS):
        for x, facet in enumerate(row):
            if facet != ".":
                image.putpixel((x, y), colors[facet])

    # Two short patches sit inside the top facet, away from the bevel.
    rng = Random(26203)
    for x, y in ((rng.randrange(7, 10), 5), (rng.randrange(4, 6), 6)):
        image.putpixel((x, y), colors["6"])
        image.putpixel((x + 1, y), colors["6"])
    return image


def barrel():
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(1, 12), (3, 10), (4, 10), (10, 4), (10, 2), (11, 1), (12, 1),
         (12, 2), (13, 2), (14, 3), (14, 5), (6, 13), (5, 13), (4, 14), (2, 14), (1, 13)],
        fill=METAL_OUTLINE,
    )
    draw.polygon([(3, 11), (11, 3), (13, 3), (13, 5), (5, 13)], fill=METAL_MID)
    draw.line([(5, 12), (12, 5)], fill=METAL_SHADOW)
    draw.line([(4, 11), (11, 4)], fill=METAL_FACE)
    draw.polygon([(9, 4), (11, 2), (11, 3), (12, 4), (10, 5)], fill=METAL_SHADOW)
    draw.line([(10, 3), (11, 2)], fill=METAL_EDGE)
    draw.polygon([(2, 12), (3, 11), (4, 11), (5, 12), (4, 13), (2, 13)], fill=METAL_MID)
    draw.line([(2, 12), (3, 11)], fill=METAL_EDGE)
    draw.line([(12, 4), (13, 3)], fill=METAL_EDGE)
    draw.point((13, 4), fill="#1c262b")
    return image


def receiver():
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(1, 7), (9, 3), (12, 3), (14, 4), (14, 8), (12, 9), (12, 10),
         (14, 11), (14, 12), (13, 13), (12, 13), (10, 11), (7, 13), (2, 12), (1, 11)],
        fill=METAL_OUTLINE,
    )
    draw.polygon([(2, 7), (9, 4), (12, 4), (13, 5), (7, 8)], fill=METAL_FACE)
    draw.polygon([(2, 8), (6, 9), (6, 12), (2, 11)], fill=METAL_MID)
    draw.polygon([(7, 9), (13, 6), (13, 8), (7, 12)], fill=METAL_SHADOW)
    draw.line([(2, 7), (8, 4)], fill=METAL_EDGE)
    draw.line([(7, 9), (13, 6)], fill=METAL_MID)
    draw.polygon([(5, 7), (9, 5), (11, 5), (7, 7)], fill=METAL_OUTLINE)
    draw.line([(8, 7), (11, 6)], fill="#81919a")
    draw.line([(10, 9), (13, 12)], fill=METAL_FACE)
    draw.point((13, 12), fill=METAL_EDGE)
    draw.line([(3, 10), (4, 10)], fill=METAL_SHADOW)
    return image


def stock():
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(1, 12), (2, 8), (4, 6), (8, 6), (10, 5), (12, 3), (14, 3),
         (14, 6), (11, 8), (9, 9), (8, 11), (5, 13), (3, 14), (2, 14)],
        fill="#392a23",
    )
    draw.polygon(
        [(3, 8), (4, 7), (8, 7), (10, 6), (12, 4), (13, 4),
         (13, 6), (10, 8), (8, 9), (7, 11), (3, 13), (2, 12)],
        fill="#764c32",
    )
    draw.polygon([(3, 8), (4, 7), (8, 7), (10, 6), (12, 4), (13, 4),
                  (11, 6), (8, 8), (5, 8), (3, 10)], fill="#a77952")
    draw.line([(4, 11), (6, 11), (8, 9), (10, 8)], fill="#583925")
    draw.line([(5, 9), (7, 9), (9, 8)], fill="#956546")
    draw.line([(2, 9), (2, 11), (1, 12), (2, 13)], fill="#3c4143")
    draw.point((2, 10), fill="#656c6c")
    return image


def cartridge_cases():
    case = Image.new("RGBA", (6, 10))
    draw = ImageDraw.Draw(case)
    draw.polygon(
        [(2, 0), (4, 0), (5, 1), (5, 3), (4, 4), (4, 6),
         (3, 9), (1, 9), (0, 8), (0, 6), (1, 3), (2, 2)],
        fill=BRASS[0],
    )
    draw.polygon([(2, 2), (4, 1), (4, 3), (3, 4), (3, 7), (2, 8), (1, 8), (1, 5)], fill=BRASS[4])
    draw.line([(1, 7), (2, 4)], fill=BRASS[6])
    draw.line([(3, 3), (4, 2)], fill=BRASS[5])
    draw.line([(2, 1), (4, 0)], fill=BRASS[7])
    draw.point((4, 1), fill=BRASS[0])
    draw.line([(1, 8), (3, 8)], fill=BRASS[5])

    group = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    group.alpha_composite(case, (1, 2))
    group.alpha_composite(case.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (9, 1))
    group.alpha_composite(case, (5, 5))
    return group


def blueprint():
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(3, 2), (12, 2), (14, 3), (15, 4), (15, 6), (13, 7),
         (13, 11), (14, 12), (14, 14), (12, 15), (3, 15), (1, 14), (1, 12), (2, 10), (2, 3)],
        fill="#273e54",
    )
    draw.polygon([(3, 5), (11, 5), (12, 6), (12, 12), (11, 14), (3, 14),
                  (2, 13), (3, 10)], fill="#456b87")
    draw.polygon([(3, 3), (12, 3), (14, 4), (14, 5), (12, 6), (4, 6), (3, 5)], fill="#7295aa")
    draw.line([(4, 3), (11, 3)], fill="#a0b5c1")
    draw.line([(4, 5), (12, 5)], fill="#51778f")
    draw.line([(13, 4), (14, 5)], fill="#45657e")
    draw.line([(5, 10), (5, 8), (8, 8), (9, 7), (11, 7)], fill="#e0e9e9")
    draw.line([(5, 10), (8, 10), (9, 9), (11, 9), (11, 8)], fill="#c3d8e0")
    draw.line([(5, 12), (11, 12)], fill="#8daebf")
    draw.point([(5, 11), (11, 11)], fill="#b1c8d0")
    draw.line([(3, 14), (11, 14), (12, 13)], fill="#63879d")
    draw.point((13, 13), fill="#45657e")
    return image


def upgrade_template():
    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(4, 1), (12, 1), (13, 2), (13, 12), (12, 13), (10, 13), (9, 14),
         (5, 14), (3, 12), (3, 2)],
        fill="#303528",
    )
    draw.polygon([(4, 2), (12, 2), (12, 11), (11, 12), (9, 12), (8, 13), (5, 13), (4, 12)],
                 fill="#596145")
    draw.polygon([(4, 2), (12, 2), (12, 3), (6, 3), (5, 4), (4, 4)], fill="#808665")
    draw.line([(4, 5), (4, 11)], fill="#6a7353")
    draw.line([(12, 5), (12, 11), (11, 12), (9, 12)], fill="#414b34")
    draw.line([(5, 12), (7, 12)], fill="#6a7353")
    emblem = "#d9d0a8"
    draw.line([(5, 7), (12, 7)], fill=emblem)
    draw.line([(7, 6), (8, 6)], fill=emblem)
    draw.polygon([(5, 8), (7, 8), (6, 9), (5, 9)], fill=emblem)
    draw.point((11, 6), fill="#c4bd92")
    draw.point((8, 8), fill="#c4bd92")
    return image


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_items(items):
    textures = ASSETS / "textures/item"
    textures.mkdir(parents=True, exist_ok=True)
    names = {"zh_cn": {}, "en_us": {}}
    for item_id, (zh_name, en_name, icon) in items.items():
        icon.save(textures / f"{item_id}.png")
        reference = f"beatjapgun:item/{item_id}"
        put_json(ASSETS / f"models/item/{item_id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": reference},
        })
        put_json(ASSETS / f"items/{item_id}.json", {
            "model": {"type": "minecraft:model", "model": reference},
        })
        key = f"item.beatjapgun.{item_id}"
        names["zh_cn"][key] = zh_name
        names["en_us"][key] = en_name
    put_json(WORKTREE / "_lang_fragment.json", names)


def vanilla_texture(archive, resource):
    with Image.open(BytesIO(archive.read(f"assets/minecraft/textures/{resource}.png"))) as image:
        return image.convert("RGBA")


def write_preview(items, client_jar):
    samples = {item_id: (name, icon) for item_id, (_, name, icon) in items.items()}
    with ZipFile(client_jar) as archive:
        samples["iron_ingot"] = ("Iron Ingot", vanilla_texture(archive, "item/iron_ingot"))
        samples["netherite_template"] = (
            "Netherite Template", vanilla_texture(archive, "item/netherite_upgrade_smithing_template"),
        )
        inventory = vanilla_texture(archive, "gui/container/inventory")
    slot = inventory.crop((7, 83, 25, 101))
    rows = (
        ("iron_ingot", "steel_ingot", "brass_ingot", "gun_barrel", "gun_receiver"),
        ("netherite_template", "ordnance_upgrade_template", "gun_stock", "cartridge_case", "gun_blueprint"),
    )

    sheet = Image.new("RGB", (744, 437), "#23292c")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(27)
    label = ImageFont.load_default(14)
    small = ImageFont.load_default(12)
    draw.text((28, 23), "BeatJapGun / Industry items", fill="#f2eee3", font=title)
    draw.text((716, 34), "MINECRAFT 26.3", fill="#b6c3c5", font=small, anchor="ra")
    draw.line([(28, 62), (716, 62)], fill="#525e5f")

    for row_index, row in enumerate(rows):
        for column, item_id in enumerate(row):
            name, icon = samples[item_id]
            sample = slot.copy()
            sample.alpha_composite(icon, (1, 1))
            x = 100 + column * 136
            y = 80 + row_index * 142
            sheet.paste(sample.resize((108, 108), Image.Resampling.NEAREST), (x - 54, y))
            name = name.replace("Ordnance Upgrade Template", "Ordnance Template")
            draw.text((x, y + 115), name, fill="#d1c8a6" if column == 0 else "#f2eee3",
                      font=label, anchor="ma")
            sheet.paste(sample, (544 + column * 18, 380 + row_index * 18))
    draw.line([(28, 368), (716, 368)], fill="#525e5f")
    draw.text((28, 383), "6x nearest-neighbor", font=label, fill="#f2eee3")
    draw.text((28, 404), "Vanilla references in the first column", font=small, fill="#d1c8a6")
    draw.text((638, 382), "1:1 / 16 px", font=small, fill="#f2eee3")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client jar used for the inventory previews")
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"Minecraft client jar not found: {args.client_jar}")

    items = {
        "steel_ingot": ("钢锭", "Steel Ingot", ingot(STEEL)),
        "brass_ingot": ("黄铜锭", "Brass Ingot", ingot(BRASS)),
        "gun_barrel": ("枪管", "Gun Barrel", barrel()),
        "gun_receiver": ("机匣", "Gun Receiver", receiver()),
        "gun_stock": ("枪托", "Gun Stock", stock()),
        "cartridge_case": ("弹壳", "Cartridge Case", cartridge_cases()),
        "gun_blueprint": ("枪械蓝图", "Gun Blueprint", blueprint()),
        "ordnance_upgrade_template": ("兵工改装模板", "Ordnance Upgrade Template", upgrade_template()),
    }
    write_preview(items, args.client_jar)
    write_items(items)


if __name__ == "__main__":
    main()
