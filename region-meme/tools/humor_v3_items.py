"""Generate the nine Humor v3 item sprites, models, and language entries.

Pass --client-jar with a Minecraft 26.3 client jar to also build the preview.
All artwork uses hand-placed pixels and flat colors on a transparent canvas.
"""

import argparse
from io import BytesIO
import json
from pathlib import Path
from textwrap import fill
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
SIZE = (16, 16)
REGIONAL = "regional_memes"
BEATJAP = "beatjap"
ASSETS = {
    REGIONAL: ROOT / "region-meme/common/src/main/resources/assets" / REGIONAL,
    BEATJAP: ROOT / "beatjap/src/main/resources/assets" / BEATJAP,
}


def pixels(rows, palette, image=None):
    """Paint a pixel map, with dots and implicit right padding transparent."""
    if image is None:
        image = Image.new("RGBA", SIZE)
    colors = {key: tuple(bytes.fromhex(hex_rgb)) + (255,) for key, hex_rgb in palette.items()}
    for y, row in enumerate(rows.strip().splitlines()):
        row = row.strip()
        if y >= SIZE[1] or len(row) > SIZE[0]:
            raise ValueError(f"Pixel row {y} falls outside the sprite: {row}")
        for x, key in enumerate(row):
            if key != ".":
                image.putpixel((x, y), colors[key])
    return image


def goods_crate():
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)
    edge = "#4a301c"
    top, left, joint, right = (7, 1), (1, 4), (8, 7), (14, 4)
    draw.polygon((top, left, (1, 11), (8, 14), (14, 11), right), fill=edge)
    draw.polygon((top, left, joint, right), fill="#ce9a51", outline=edge)
    draw.polygon((left, joint, (8, 14), (1, 11)), fill="#ac713b", outline=edge)
    draw.polygon((joint, right, (14, 11), (8, 14)), fill="#8b572f", outline=edge)
    # Two lid planks, a front cross-brace, and dark nail heads.
    draw.line(((3, 4), (7, 2), (10, 3)), fill="#e4b16a")
    draw.line(((5, 5), (10, 3)), fill="#936234")
    draw.line(((7, 6), (12, 4)), fill="#b47a40")
    draw.line(((2, 7), (7, 9)), fill="#754c2c")
    draw.line(((2, 10), (7, 12)), fill="#754c2c")
    draw.polygon(((2, 9), (5, 7), (7, 8), (3, 11), (2, 10)), fill="#d09a57")
    draw.line(((9, 9), (13, 7)), fill="#633e29")
    draw.line(((9, 12), (13, 10)), fill="#633e29")
    draw.line(((13, 6), (13, 10)), fill="#aa713d")
    draw.point(((3, 10), (6, 8), (12, 7)), fill=edge)
    return image


def scam_note():
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)
    edge = "#75685a"
    draw.polygon(((1, 8), (10, 2), (12, 3), (14, 6), (14, 8), (5, 14), (2, 12),
                  (1, 10)), fill=edge)
    draw.polygon(((2, 9), (11, 4), (13, 7), (13, 8), (5, 13), (3, 12)), fill="#c5b395")
    draw.polygon(((2, 8), (10, 3), (13, 7), (5, 12)), fill="#f4ebd5")
    draw.polygon(((8, 4), (10, 3), (13, 7), (11, 8)), fill="#ded1b7")
    draw.line(((8, 4), (11, 8)), fill="#b7a98e")
    draw.point(((5, 8), (6, 7), (7, 7), (6, 10), (8, 9), (9, 8)), fill="#5e4d40")
    draw.point(((4, 8), (7, 9), (10, 8)), fill="#968069")
    return image


def scrap_iron():
    return pixels("""
        .
        ...oo
        ..olo....oo
        ...ol...omro
        ...omo.omlro
        ....osomlrsro
        .....olmrrsoo
        ...oomlhssoo..oo
        ..omllmsssoo.om
        .omlhmrrrrsoomo
        .ommmrbsrrmloo
        ..osrrsbslmsso
        ...oossomsrso
        .....ooossso
        ........ooo
    """, {
        "o": "3c3433", "s": "585452", "m": "777c79", "l": "a8aaa0",
        "h": "cbc7b4", "r": "955536", "b": "ae6b42",
    })


def platter(body, rim, shade, edge):
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)
    draw.polygon(((0, 8), (3, 6), (12, 6), (15, 8), (15, 10), (13, 12),
                  (10, 13), (5, 13), (2, 12), (0, 10)), fill=shade, outline=edge)
    draw.polygon(((1, 8), (4, 7), (11, 7), (14, 8), (14, 10), (12, 11),
                  (9, 12), (6, 12), (3, 11), (1, 10)), fill=rim)
    draw.polygon(((2, 9), (4, 8), (11, 8), (13, 9), (11, 10), (5, 10)), fill=body)
    return image


def shrimp_platter():
    plate = platter("#c3bab1", "#f6eee0", "#b0a49b", "#615555")
    return pixels("""
        .
        .
        ..........oo
        ..a......ohto.o
        .a.ooo..othrorr
        ..ohto..ororo
        .ohkrto..orrro
        .orortto...oo
        ..o.ottro..roo
        .....orroortr
        ......otorTro
        .......oTrroo
        ........ooo
    """, {
        "o": "7a2c24", "r": "c54332", "t": "e36544", "h": "fc9f77",
        "k": "492725", "a": "a6533a", "T": "f18e68",
    }, plate)


def laohuo_soup():
    return pixels("""
        .
        .
        .....oooooo
        ...oohhhhhhoo
        ..ohhabbbabhho
        .ohabgabaabbaho
        oohabbbwgbbbahoo
        ohdhabbbbbbhdhho
        oooodddhdddoosoo
        .ooshhhddddsooo
        ..osmmddddsso
        ...osdddmmso
        ....ossssso
        .....ooooo
    """, {
        "o": "442a20", "s": "71432e", "d": "9e6443", "m": "b47550",
        "h": "ce9266", "b": "582b20", "a": "6d3525", "g": "925130",
        "w": "b26b34",
    })


def jianshouqing_stir_fry():
    plate = platter("#aeaea0", "#e4e6ce", "#9da99c", "#4e5b54")
    return pixels("""
        .
        .
        .
        ....oooo
        ...ohhrt..ooo
        ..ohrrot.ohhro
        ..ottcbo.orrtbo
        ...ocbp..tbcco
        .orr.opoo.otbo
        .oqrra..ohrtoo
        ..oraa..orrtbo
        ...oo....otco
    """, {
        "o": "654138", "h": "dea06a", "r": "a96d45", "t": "e1c79e",
        "b": "316781", "c": "70a7ad", "p": "e2d2ae", "q": "ca8666",
        "a": "8a543d",
    }, plate)


def qin_brick():
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)
    edge = "#364447"
    left, back, right, front = (1, 6), (10, 3), (14, 6), (5, 9)
    draw.polygon((front, right, (14, 10), (5, 13)), fill="#596b6e", outline=edge)
    draw.polygon((left, front, (5, 13), (1, 10)), fill="#718084", outline=edge)
    draw.polygon((left, back, (12, 4), right, front), fill="#90a19d", outline=edge)
    draw.line(((3, 6), (10, 4)), fill="#a8b6b1")
    # Repeat a shallow lozenge relief along the broad face.
    for x, y in ((5, 7), (9, 6)):
        draw.point(((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1)), fill="#61777a")
        draw.point((x, y), fill="#b4bdb2")
    draw.line(((7, 11), (10, 10)), fill="#74878a")
    return image


def mango():
    return pixels("""
        .
        ..........oo
        .......ooogg
        .....oogkkgo
        ....ogkkyyggo
        ...ogkyhhyydko
        ..ogyhhyyddkgo
        ..okyhyydyddgo
        .okyyyddyyddgo
        .okyyddyddrko
        .oddyddddrrgo
        .odddddrrrgo
        ..odrrrrgoo
        ...orrooo
        ....oo
    """, {
        "o": "5e4e20", "g": "637b33", "k": "9f9e39", "y": "f0be43",
        "h": "ffdc72", "d": "dfa036", "r": "b47728",
    })


def liangmin_pass_fake():
    return pixels("""
        .
        .
        ..oooooo
        .ohhhhhhooooo
        .ohhhhpphhhhho
        .ohfoopppiispho
        .ooflfohpppsiho
        .oflkffhsipppho
        .ofllkfoppsroho
        .ofkkfohppRrrhoo
        .ofoolspprpRrpo
        ..oppspppRrRpo
        ..oppiipprrspo
        ...ooooopsspo
        ........oooo
    """, {
        "o": "77604d", "h": "f1ddae", "p": "ddc293", "f": "90847a",
        "l": "b6ae9a", "k": "586267", "s": "bfa077", "i": "786554",
        "r": "a35043", "R": "be6750",
    })


ITEMS = (
    (REGIONAL, goods_crate, "货箱", "Goods Crate"),
    (REGIONAL, scam_note, "纸条", "Folded Note"),
    (REGIONAL, scrap_iron, "废铁", "Scrap Iron"),
    (REGIONAL, shrimp_platter, "大虾一盘", "Shrimp Platter"),
    (REGIONAL, laohuo_soup, "老火汤", "Slow-simmered Soup"),
    (REGIONAL, jianshouqing_stir_fry, "见手青炒肉", "Bolete and Pork Stir-Fry"),
    (REGIONAL, qin_brick, "秦砖", "Qin Brick"),
    (REGIONAL, mango, "芒果", "Mango"),
    (BEATJAP, liangmin_pass_fake, "良民证", "Good Citizen Pass"),
)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def generate():
    labels = {"zh_cn": {}, "en_us": {}}
    sprites = []
    for namespace, draw, zh_name, en_name in ITEMS:
        item_id = draw.__name__
        assets = ASSETS[namespace]
        resource = f"{namespace}:item/{item_id}"
        image = draw()
        texture = assets / "textures/item" / f"{item_id}.png"
        texture.parent.mkdir(parents=True, exist_ok=True)
        image.save(texture)
        write_json(assets / "items" / f"{item_id}.json", {
            "model": {"type": "minecraft:model", "model": resource},
        })
        write_json(assets / "models/item" / f"{item_id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": resource},
        })
        key = f"item.{namespace}.{item_id}"
        labels["zh_cn"][key] = zh_name
        labels["en_us"][key] = en_name
        sprites.append((image, en_name))
    write_json(ROOT / "_lang_fragment.json", labels)
    return sprites


def render_preview(client_jar, sprites):
    references = []
    with ZipFile(client_jar) as jar:
        for name in ("bread", "mushroom_stew", "rabbit_stew", "brick", "paper", "iron_ingot",
                     "chest_minecart"):
            data = jar.read(f"assets/minecraft/textures/item/{name}.png")
            with Image.open(BytesIO(data)) as texture:
                references.append((texture.convert("RGBA"), name.replace("_", " ").title()))
    with Image.open(ASSETS[BEATJAP] / "textures/item/liangmin_black_card.png") as card:
        references.append((card.convert("RGBA"), "Black Gold Card"))

    canvas = Image.new("RGB", (1612, 316), "#ece8df")
    draw = ImageDraw.Draw(canvas)
    ink = "#302b26"
    label = ImageFont.load_default(size=13)
    heading = ImageFont.load_default(size=19)
    draw.text((25, 20), "RegionMemes / Humor v3", fill=ink, font=heading)
    draw.text((1308, 20), "Minecraft 26.3", fill=ink, font=heading)
    draw.text((1308, 239), "Black Gold Card is an existing BeatJap item.", fill=ink, font=label)
    draw.line(((1282, 19), (1282, 291)), fill="#c9c0b3")
    for y, text in ((55, "1x"), (127, "8x")):
        draw.text((25, y), text, fill=ink, font=label)

    for index, (image, name) in enumerate(sprites):
        center = 116 + 136 * index
        x = center - 8
        draw.rectangle((x - 8, 49, x + 23, 80), fill="#cbc7be", outline="#b7b0a4")
        canvas.paste(image, (x, 57), image)
        zoom = image.resize((128, 128), Image.Resampling.NEAREST)
        canvas.paste(zoom, (center - 64, 122), zoom)
        draw.text((center, 259), fill(name, width=17), fill=ink, font=label,
                  anchor="ma", align="center", spacing=1)

    for index, (image, name) in enumerate(references):
        x, y = 1329 + 70 * (index % 4), 53 + 91 * (index // 4)
        zoom = image.resize((48, 48), Image.Resampling.NEAREST)
        canvas.paste(zoom, (x - 24, y), zoom)
        draw.text((x, y + 53), name.replace(" ", "\n", 1), fill=ink, font=label,
                  anchor="ma", align="center", spacing=0)

    path = ROOT / "_preview/humor_v3_items.png"
    path.parent.mkdir(exist_ok=True)
    canvas.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, help="Minecraft 26.3 client jar for the preview")
    args = parser.parse_args()
    sprites = generate()
    if args.client_jar is not None:
        render_preview(args.client_jar, sprites)


if __name__ == "__main__":
    main()
