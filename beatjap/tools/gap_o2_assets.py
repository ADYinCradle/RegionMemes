"""Generate O2's nine inventory icons, language fragment, and comparison sheet."""

import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
WORKTREE = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = 16
SEED = 260302


@dataclass(frozen=True)
class ItemIcon:
    name: str
    chinese: str
    english: str
    preview_label: str
    palette: dict[str, str]
    pixels: str
    glint_positions: tuple[tuple[int, int], ...] = ()

    @property
    def item_id(self):
        return f"o2_{self.name}"


# Each character represents one texel. Dots and omitted trailing columns are clear.
ICONS = (
    ItemIcon(
        "nationalist_canteen", "國軍水壺", "Nationalist Army Canteen", "Nationalist canteen",
        {"o": "#313222", "s": "#515333", "m": "#707447", "h": "#909660",
         "l": "#adb278", "t": "#a77f4d", "d": "#655035",
         "a": "#a7ada2", "b": "#646f65", "*": "#d2d7cc"},
        # Round canvas cover, a metal cap, and a loose woven sling.
        """
        .
        .....oooo
        .....oaao
        .....obbo...oo
        ....oohhoo.otdo
        ...olhhhmsootdo
        ..olhmmmmssoddo
        .olhhmmmmmso.do
        .olhmmmmmmsodo
        .ohhmmmmmssooo
        .ohmmmmmssso
        ..ommmssssso
        ..oomssssso
        ....oossoo
        ......oo
        .
        """,
        glint_positions=((6, 2), (7, 2)),
    ),
    ItemIcon(
        "japanese_canteen", "日軍水筒", "Japanese Army Water Bottle", "Japanese canteen",
        {"o": "#3b2a1c", "s": "#623d27", "m": "#805537", "h": "#a3754b",
         "c": "#c3915c", "t": "#d1b37a", "w": "#ae8a54", "d": "#7e603b"},
        # Khaki-painted bottle with a cork, cap retainer, and fitted web harness.
        """
        .
        ......oooo
        ......occo
        ......ohso
        .....ootwooo
        ....ohhtwmmso
        ...ohhhtwmmso
        ...ohmhtwmmsso
        ..ottwwtwwdddo
        ..owwwwdwdddoo
        ..ohhmmtwmmsoo
        ..ohmmmtwmsoo
        ...ommmtdsso
        ....osstdso
        .....ooooo
        .
        """,
    ),
    ItemIcon(
        "nationalist_first_aid_packet", "國軍急救包", "Nationalist Army First Aid Packet", "Nationalist first aid",
        {"o": "#30352b", "s": "#4a5344", "m": "#64745c", "h": "#84967b",
         "l": "#9baa8d", "p": "#eee2c2", "q": "#c9b893", "r": "#a64336"},
        # Canvas flap and a stitched-on cloth badge. The cross is a pictogram.
        """
        .
        .
        .........ooo
        ......ooolhso
        ...ooolllllmso
        .oolhhhhhhmmso
        .olhhpppppmsoo
        .omhhpprppmso
        .omhhprrrpmsso
        .omhmpprpqmmsso
        .ommmpqqqqmmssso
        ..ommmmmmmssssoo
        ...osssssssssoo
        ....ooooooossso
        ...........ooo
        .
        """,
    ),
    ItemIcon(
        "japanese_first_aid_packet", "日軍急救包", "Japanese Army First Aid Packet", "Japanese first aid",
        {"o": "#4e3522", "s": "#8d623c", "m": "#b98d56", "h": "#d0a96c",
         "l": "#ebcb91", "p": "#efd9a5", "r": "#a44736", "i": "#775039"},
        # A folded waxed wrapper with a stamped label and a shaded side.
        """
        .
        .
        ..........oo
        .......ooolmo
        ....ooollllmoo
        ..oolllllllllmo
        ..omhhprppphmo
        ..omhprrrpphso
        ..omhpprppphso
        ..omhpiiipmhso
        ..omhpppiimhso
        ..ommmmmmmmsso
        ...osssssssooo
        ....ooooooo
        .
        .
        """,
    ),
    ItemIcon(
        "sulfa_powder", "磺胺粉", "Sulfanilamide Powder", "Sulfa powder",
        {"o": "#3b3b32", "s": "#796d52", "m": "#b3a180", "h": "#d6c39b",
         "l": "#f0e2bc", "b": "#506f77", "c": "#78938c", "p": "#fff2ce"},
        # A small paper sachet torn at one corner, with a cluster of powder grains.
        """
        .
        .
        .......oooo
        .....oollmso
        ....olllccso
        ...olhhccbo
        ...olhccblo
        ..olhccbhlso
        ..ohlbhlmso
        ..ohhllmsop
        ..omhmmsohpp
        ...ossooohpp
        ....ooo.shhmp
        .........ms
        .
        .
        """,
    ),
    ItemIcon(
        "liangmin_certificate", "良民證", "Civilian Identity Certificate", "Liangmin certificate",
        {"o": "#59462d", "s": "#b4996c", "p": "#e6d0a0", "l": "#f5e3ba",
         "i": "#867657", "f": "#c4bbb0", "g": "#9b8d80", "d": "#5e544a",
         "r": "#a44937", "v": "#c57459"},
        # A mounted portrait and square red seal on yellowed stock.
        """
        .
        .......ooooo
        ....ooolllllo
        ..oollliiiilo
        ..olpffffplpo
        ..olpfdgfplpo
        ..olpfdgfpiio
        ..olpggdfpipo
        ..olpdddgpipo
        ..olppppppppo
        ..olpiiprrrso
        ..olpppprprso
        ..olpppprrvso
        ...olsssssoo
        ....oooooo
        .
        """,
    ),
    ItemIcon(
        "special_pass", "特別通行證", "Special Travel Pass", "Special travel pass",
        {"o": "#59452c", "s": "#b6996c", "p": "#efdbad", "l": "#fff0cc",
         "i": "#887656", "r": "#a54b37", "v": "#ca8262"},
        # A wide folded slip, ruled in red, with a round seal by the fold.
        """
        .
        .
        ...........oo
        ........ooollo
        .....ooollllllo
        ..ooolppppvvpso
        .olpprrrvvpppso
        .olpvvpppsprrso
        .oliiipiisrppro
        .olpppiipprpvso
        ..olpppppsprso
        ...olsssssssso
        ....ooooooooo
        .
        .
        .
        """,
    ),
    ItemIcon(
        "nationalist_officer_id", "國軍軍官證", "Nationalist Army Officer ID", "Nationalist officer ID",
        {"o": "#283341", "s": "#33485f", "b": "#42627e", "h": "#587b97",
         "p": "#e9d7aa", "l": "#f7e8c9", "i": "#ae956b",
         "a": "#cedeec", "w": "#f2f5e9", "r": "#aa4d3f"},
        # A blue booklet with a white-sun device and the stamped insert sticking out.
        """
        .
        .........oooo
        ......ooolllpo
        ...ooolllpppio
        ..olpppiipiipo
        ..oooolppppipo
        ..ohhboooppipo
        ..ohbbabsoripo
        ..ohbawaborpo
        ..ohawwwaorpo
        ..ohbawabssoo
        ..ohbbabbsso
        ..osbsbbssso
        ...ooossssso
        ......oooooo
        .
        """,
    ),
    ItemIcon(
        "japanese_officer_id", "日軍軍官證", "Japanese Army Officer ID", "Japanese officer ID",
        {"o": "#43282b", "s": "#63383b", "m": "#8a5050", "h": "#ad6963",
         "l": "#f7e5bc", "p": "#e3cca0", "i": "#a99370",
         "r": "#a84739", "v": "#cb785e", "g": "#d8ae68"},
        # An open burgundy booklet with a small star device and a sealed page.
        """
        .
        .
        ...........ooo
        ..ooo...ooolpoo
        .ohhmoolllpppio
        .ohmgmollpiipio
        .ohmgmolppipio
        .oggggolprrrio
        .ohggmmolprprio
        .ohgmgmoilprvio
        .ommmmsosppiso
        .osmmmsossssoo
        ..oosssoooooo
        ....ooo
        .
        .
        """,
    ),
)

VANILLA_REFS = (
    ("bread", "Bread"),
    ("cookie", "Cookie"),
    ("mushroom_stew", "Mushroom stew"),
    ("honey_bottle", "Honey bottle"),
    ("golden_carrot", "Golden carrot"),
    ("paper", "Paper"),
    ("book", "Book"),
)
EXISTING_REFS = (
    ("liangmin_black_card", "Black card"),
    ("puyi_work_badge", "Puyi work badge"),
)


def draw_icon(spec):
    rows = spec.pixels.split()
    if len(rows) != SIZE or any(len(row) > SIZE for row in rows):
        raise ValueError(f"{spec.item_id}: pixel map must fit {SIZE}×{SIZE}")

    palette = {key: tuple(bytes.fromhex(color[1:])) + (255,) for key, color in spec.palette.items()}
    icon = Image.new("RGBA", (SIZE, SIZE))
    for y, row in enumerate(rows):
        for x, texel in enumerate(row):
            if texel != ".":
                icon.putpixel((x, y), palette[texel])

    # Keep the only seeded variation on the metal cap's hand-selected highlight.
    if spec.glint_positions:
        rng = random.Random(f"{SEED}:{spec.item_id}")
        icon.putpixel(rng.choice(spec.glint_positions), palette["*"])
    return icon


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_items(icons):
    translation_path = WORKTREE / "_lang_fragment.json"
    translations = (
        json.loads(translation_path.read_text(encoding="utf-8"))
        if translation_path.exists()
        else {"zh_cn": {}, "en_us": {}}
    )
    texture_dir = ASSETS / "textures/item"
    texture_dir.mkdir(parents=True, exist_ok=True)
    for spec, icon in zip(ICONS, icons, strict=True):
        item_id = spec.item_id
        model = f"beatjap:item/{item_id}"
        icon.save(texture_dir / f"{item_id}.png")
        put_json(ASSETS / f"items/{item_id}.json", {"model": {"type": "minecraft:model", "model": model}})
        put_json(ASSETS / f"models/item/{item_id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": model},
        })
        key = f"item.beatjap.{item_id}"
        translations["zh_cn"][key] = spec.chinese
        translations["en_us"][key] = spec.english
    put_json(translation_path, translations)


def read_references(client_jar):
    references = []
    with ZipFile(client_jar) as archive:
        for name, label in VANILLA_REFS:
            data = archive.read(f"assets/minecraft/textures/item/{name}.png")
            with Image.open(BytesIO(data)) as source:
                references.append((label, source.convert("RGBA")))
    for name, label in EXISTING_REFS:
        with Image.open(ASSETS / f"textures/item/{name}.png") as source:
            references.append((label, source.convert("RGBA")))
    return references


def stamp_icon(sheet, icon, center_x, top, scale):
    side = SIZE * scale
    sprite = icon.resize((side, side), Image.Resampling.NEAREST)
    sheet.paste(sprite, (center_x - side // 2, top), sprite)


def write_preview(icons, references):
    pitch = 132
    left = 47
    reference_x = left + len(icons) * pitch + 20
    sheet = Image.new("RGB", (reference_x + 337, 268), "#eee9df")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=19)
    label = ImageFont.load_default(size=12)
    caption = ImageFont.load_default(size=11)
    ink = "#3c3229"
    muted = "#6c5e51"

    draw.text((left, 15), "O2  Field supplies and documents", font=title, fill=ink)
    draw.text((reference_x, 15), "Minecraft 26.3 & existing items", font=title, fill=ink)
    draw.line((reference_x - 13, 14, reference_x - 13, 250), fill="#c9baa8")
    draw.text((15, 63), "1x", font=label, fill=muted, anchor="lm")
    draw.text((15, 151), "8x", font=label, fill=muted, anchor="lm")

    for index, (spec, icon) in enumerate(zip(ICONS, icons, strict=True)):
        start = left + index * pitch
        center = start + pitch // 2
        draw.rectangle((center - 13, 50, center + 12, 75), fill="#d9d0c1")
        draw.rectangle((start + 2, 88, start + pitch - 3, 223), fill="#e6ded1")
        stamp_icon(sheet, icon, center, 55, 1)
        stamp_icon(sheet, icon, center, 92, 8)
        draw.text((center, 235), spec.preview_label, font=label, fill=ink, anchor="mt")

    for index, (name, icon) in enumerate(references):
        row, column = divmod(index, 3)
        start = reference_x + column * 105
        center = start + 48
        top = 45 + row * 68
        draw.rectangle((start, top, start + 96, top + 49), fill="#e6ded1")
        stamp_icon(sheet, icon, center, top + 1, 3)
        draw.text((center, top + 53), name, font=caption, fill=ink, anchor="mt")

    path = WORKTREE / "_preview/gap_o2.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="path to the 26.3 client JAR")
    args = parser.parse_args()

    icons = [draw_icon(spec) for spec in ICONS]
    references = read_references(args.client_jar)
    write_preview(icons, references)
    write_items(icons)


if __name__ == "__main__":
    main()
