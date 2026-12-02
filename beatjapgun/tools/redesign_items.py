"""Generate the 16 px redesign items, language fragment, and 26.3 comparison."""

import argparse
import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from random import Random
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
WORKTREE = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjapgun"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = 16
SCALE = 8


@dataclass(frozen=True)
class Label:
    zh: str
    en: str


@dataclass(frozen=True)
class Item:
    id: str
    label: Label
    image: Image.Image


def sprite(art, symbols, colors):
    rows = art.split()
    width = max(map(len, rows))
    if width > SIZE or len(rows) > SIZE:
        raise ValueError(f"Sprite exceeds {SIZE}×{SIZE}: {width}×{len(rows)}")
    palette = {symbol: ImageColor.getrgb(color) + (255,)
               for symbol, color in zip(symbols, colors, strict=True)}
    left, top = (SIZE - width) // 2, (SIZE - len(rows)) // 2
    image = Image.new("RGBA", (SIZE, SIZE))
    for y, row in enumerate(rows, top):
        for x, symbol in enumerate(row, left):
            if symbol != ".":
                image.putpixel((x, y), palette[symbol])
    return image


def item(item_id, zh, en, art, symbols, *colors):
    return Item(item_id, Label(zh, en), sprite(art, symbols, colors))


def compressed_gold():
    return item("compressed_enchanted_gold", "压缩附魔金", "Compressed Enchanted Gold", """
        .........ooo
        ......ooohtho
        ...ooohhhtmtho
        .oohhttttmmttho
        ohttttttttthhso
        ohtttthhhhhsdso
        ohhhhhssddsmdso
        ohsdddsmmmmdsoo
        osdmmmmmdddsoo
        .osdmmddsooo
        .oosssooo
        ..oooo
    """, "odsmth", "#503723", "#77522c", "#956937", "#ae823e", "#c49c52", "#e1bc6b")


# A rounded chest plate with a rolled edge, four rivets and a canvas loop.
# The edge mark (a) takes the tier's finish without changing the family's form.
PLATE_ART = """
    ................
    ......ooooo
    ....oohhhmmob
    ...ohhrmmmrsaob
    ..ohhmmmmmmssaob
    ..ohhmmmmmmmsabB
    ..ohmmmmmmmmstaB
    ..ohmmmmmmmmsaaB
    ..ohmmmmmmmmsaB
    ..ohhmmmmmmstaB
    .bohrmmmmmmssaB
    bBoohmmmmsrsao
    bBBoohsssssao
    .bBBooaaaaoo
    ..bBoooooooo
    ...bB
"""
PLATE_SYMBOLS = "obBhmsatr"
PLATE_TIERS = (
    (
        "iron_plate_insert", Label("土制铁插板", "Improvised Iron Insert"),
        ("#373a38", "#98815d", "#64533d", "#abae9f", "#858b84",
         "#646d68", "#515c58", "#767e75", "#d1cabb"),
        ((6, 5), (9, 9)),
    ),
    (
        "carburized_steel_plate", Label("渗碳装甲钢板", "Carburized Steel Plate"),
        ("#252e37", "#80755a", "#554d40", "#82909a", "#676f77",
         "#485667", "#324c65", "#526a81", "#b0b6b5"),
        ((7, 5), (10, 7), (6, 9)),
    ),
    (
        "diamond_laminate_plate", Label("金刚石夹层钢板", "Diamond Laminate Plate"),
        ("#243034", "#827d5f", "#535345", "#9aaba6", "#6d7f7f",
         "#506365", "#68a99d", "#92c3b5", "#c4ccc0"),
        ((6, 5), (9, 7), (6, 10)),
    ),
    (
        "netherite_lined_plate", Label("下界合金衬板", "Netherite-Lined Plate"),
        ("#232224", "#50453d", "#352e29", "#767275", "#514d52",
         "#3a383e", "#44404a", "#615b63", "#968b83"),
        ((8, 5), (6, 8), (10, 9)),
    ),
)


def darken(color):
    return "#" + "".join(f"{round(channel * 0.79):02x}" for channel in ImageColor.getrgb(color))


def armor_inserts():
    rng = Random(2603)
    intact, broken = [], []
    for item_id, label, colors, impacts in PLATE_TIERS:
        intact.append(Item(item_id, label, sprite(PLATE_ART, PLATE_SYMBOLS, colors)))

        damaged = sprite(PLATE_ART, PLATE_SYMBOLS, tuple(map(darken, colors)))
        draw = ImageDraw.Draw(damaged)
        # Shade the upper wall of each dent and catch the light on its lower lip.
        for x, y in impacts:
            draw.point((x, y - 1), fill=darken(colors[5]))
            draw.line((x - 1, y, x + 1, y), fill=darken(colors[5]))
            draw.point((x, y), fill="#211e20")
            draw.point((x + rng.randrange(2), y + 1), fill=darken(colors[3]))
        broken.append(Item(
            f"{item_id}_broken", Label(f"破损的{label.zh}", f"Damaged {label.en}"), damaged,
        ))
    return intact, broken


def power_materials():
    return [
        item("copper_wire_coil", "铜线圈", "Copper Wire Coil", """
            ..........ooo
            ........oohmbo
            ......oocsccbo
            ....oocsaccsbo
            ..oocsaccsccbo
            .ohhsaccsccbo
            ohmmocsccsbo
            ohbohocsbo
            ombohoboo
            ommmbboo
            .obbooo
            ..ooo
        """, "obmhsca", "#423026", "#745333", "#9d784a", "#c09e67",
             "#925338", "#bf744c", "#e29a69"),
        item("electric_motor", "电机", "Electric Motor", """
            .....oo.oo
            .....co.co
            ...oocootco
            .oohshshthmo
            ohtshtstmaoao
            omsmtstmaoddooo
            omsmtstmdoatthto
            omsmsmsaodmmmooo
            .odmdmdaodtooo
            ..oooodmadmo
            ...omoooooo
            ..odddoo.ddo
            ..oooo..ooo
        """, "odsmthac", "#252c2e", "#3b4547", "#495556", "#657273",
             "#83908e", "#a6b0a7", "#555f61", "#ba8156"),
        item("rubber", "橡胶", "Rubber", """
            .....ooooo
            ...oohhhmmoo
            .oohhhmmmmmsso
            ohhmmmmmmssssso
            ohmmmsssssddddo
            ossssssdddddodo
            osddddddddddodo
            .osddddddddodo
            .osdddddddodo
            ..osssdddooo
            ...ooooooo
        """, "odsmh", "#292322", "#413330", "#594742", "#6b5550", "#8b7167"),
        item("diesel_bucket", "桐油裂化柴油桶", "Cracked Tung Oil Diesel Bucket", """
            .....ooooo
            ...oohttttoo
            ..ohaagaaashoo
            .ohaagyyaasasto
            .ohaaaaaassmoo
            .ottttaasmddoo
            .ohhhtmmmssmo
            ..ohhtmddsmmo
            ..ohhtmddsmso
            ..ohttmddssdo
            ...ottmddsoo
            ...ommdssoo
            ....oooooo
        """, "odsmthagy", "#363937", "#575650", "#7a7667",
             "#969488", "#b8b8a7", "#e3debe", "#a46d32", "#d19b49", "#e8bf6a"),
        item("wrench", "扳手", "Adjustable Wrench", """
            .........ooo.oo
            ........ohtooto
            .......ohtootto
            .......ohotttdo
            ......ohodtddo
            .....ohtohtso
            ....ohtsdhdo
            ...ohtsddoo
            ..ohtsdoo
            .ohtsdo
            ohosdo
            omodo
            .ooo
        """, "odsmth", "#303535", "#525957", "#686f6b", "#7d8580",
             "#9ba59c", "#c8cec0"),
    ]


def vehicle_parts():
    return [
        item("armor_steel_sheet", "装甲钢板", "Armor Steel Sheet", """
            ...........oo
            .......oooohho
            ...oooohhmmmmho
            ooohhmmmmmmmmhso
            ohhmmmmmmmmmhsto
            ommmmmmdddeetsto
            oddeeeehhhhhtsto
            ohehhhttttssdoo
            ottttssddoooo
            osddddooo
            oooooo
        """, "odsemth", "#2c3436", "#445153", "#566565", "#8d9a94",
             "#74817e", "#697773", "#a4afa6"),
        item("engine", "发动机", "Engine", """
            ......oooo
            ...ooohhmmoo
            ..ohhtmmtmmoboo
            .ottttssssobgbo
            .otshshshoobbbo
            .othmsmsmoboobo
            .otshshshoobobo
            .omddddddoboobo
            .ohsmsssdobboo
            ohsmhtmssddbo
            ohshtoosdddo
            .ostodsddoo
            ..osddooo
            ...ooo
        """, "odsmthbg", "#272e2d", "#3b4646", "#535f5e", "#687471",
             "#87918a", "#aab3a4", "#74503d", "#ab7c57"),
        item("track_link", "履带节", "Track Link", """
            ...........ooo
            .......oo.ohhdo
            ...oo.ohsod.odoo
            ..ohsoo.odhddsdo
            .od.odddshmdmsdo
            .oddshhmdhmdmsoo
            ohhhhmhmdhmdmdo
            odhmmdhmdmdddoo
            oddmmdmdddodoo
            .odddododo
            ..ooo.oooo
        """, "odsmh", "#303131", "#494f4e", "#5c615c", "#777d72", "#a2a495"),
        item("tire", "轮胎", "Tire", """
            .....oooo
            ...oobbdsoo
            ..obbdddmdso
            .obbdddddmddo
            .obddhhmddmso
            obddhmssmdddso
            obdhmsodsmddso
            obdhmsodsmddso
            obdhmsdssmddso
            .obdmsssmdddso
            .obddmmmdmdso
            ..obbbdddmdso
            ...obbbddso
            ....oooooo
        """, "odsmbh", "#232627", "#393d3e", "#595f5e", "#787f7b",
             "#505453", "#a7aaa0"),
    ]


VANILLA = (
    ("iron_ingot", Label("铁锭", "Iron Ingot")),
    ("gold_ingot", Label("金锭", "Gold Ingot")),
    ("bucket", Label("桶", "Bucket")),
    ("golden_apple", Label("附魔金苹果底图", "Enchanted Apple Base")),
    ("minecart", Label("矿车", "Minecart")),
)


def vanilla_items(client_jar):
    references = []
    with ZipFile(client_jar) as jar:
        for texture, label in VANILLA:
            path = f"assets/minecraft/textures/item/{texture}.png"
            with Image.open(BytesIO(jar.read(path))) as source:
                references.append(Item(texture, label, source.convert("RGBA")))
    return references


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def write_icon(entry):
    texture = ASSETS / "textures/item" / f"{entry.id}.png"
    texture.parent.mkdir(parents=True, exist_ok=True)
    entry.image.save(texture)

    resource = f"beatjapgun:item/{entry.id}"
    put_json(ASSETS / "models/item" / f"{entry.id}.json", {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": resource},
    })
    put_json(ASSETS / "items" / f"{entry.id}.json", {
        "model": {"type": "minecraft:model", "model": resource},
    })


def preview_fonts():
    for path in (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    ):
        if path.is_file():
            return "zh", tuple(ImageFont.truetype(str(path), size) for size in (32, 17, 13))
    return "en", tuple(ImageFont.load_default(size=size) for size in (32, 17, 12))


def write_preview(gold, intact, broken, power, vehicle, vanilla):
    lang, (title, heading, caption) = preview_fonts()
    sheet = Image.new("RGB", (1112, 1092), "#e6e1d4")
    draw = ImageDraw.Draw(sheet)
    ink, subtle = "#293335", "#51605a"
    draw.text((32, 20), "BeatJapGun", font=title, fill=ink)
    draw.text((34, 66), "Minecraft 26.3  /  16 × 16  /  8×", font=caption, fill=subtle)

    def section(label, x, y, width):
        draw.line((x, y, x + width - 1, y), fill="#aaa89b")
        draw.text((x, y + 8), getattr(label, lang), font=heading, fill=ink)

    def tiles(entries, x, y, width):
        step = width // len(entries)
        for index, entry in enumerate(entries):
            left = x + index * step
            draw.rectangle((left, y, left + step - 11, y + 133), fill="#c6c7bc")
            pixels = entry.image.resize((SIZE * SCALE, SIZE * SCALE), Image.Resampling.NEAREST)
            sheet.paste(pixels, (left + (step - 10 - pixels.width) // 2 - 5, y + 3), pixels)
            # Include the inventory-scale sprite beside each enlargement.
            sheet.paste(entry.image, (left + step - 31, y + 111), entry.image)
            draw.text((left + (step - 10) // 2, y + 147), getattr(entry.label, lang),
                      font=caption, fill=ink, anchor="mm")

    section(Label("附魔材料", "Enchanted Material"), 32, 94, 174)
    section(Label("原版对照", "Vanilla Reference"), 216, 94, 874)
    tiles([gold], 32, 128, 174)
    tiles(vanilla, 216, 128, 874)
    section(Label("防弹插板", "Armor Inserts"), 32, 298, 1058)
    tiles(intact, 32, 332, 1058)
    tiles(broken, 32, 504, 1058)
    section(Label("电力材料", "Power Materials"), 32, 674, 1058)
    tiles(power, 32, 708, 1058)
    section(Label("载具零件", "Vehicle Parts"), 32, 880, 1058)
    tiles(vehicle, 32, 914, 1058)

    path = WORKTREE / "_preview/art-gr-items.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client jar for the vanilla preview row")
    args = parser.parse_args()

    vanilla = vanilla_items(args.client_jar)
    gold = compressed_gold()
    intact, broken = armor_inserts()
    power, vehicle = power_materials(), vehicle_parts()
    names = {"zh_cn": {}, "en_us": {}}
    for entry in (gold, *intact, *broken, *power, *vehicle):
        write_icon(entry)
        key = f"item.beatjapgun.{entry.id}"
        names["zh_cn"][key] = entry.label.zh
        names["en_us"][key] = entry.label.en
    put_json(WORKTREE / "_lang_fragment.json", names)
    write_preview(gold, intact, broken, power, vehicle, vanilla)


if __name__ == "__main__":
    main()
