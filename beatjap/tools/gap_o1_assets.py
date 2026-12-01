"""Generate O1's eight inventory icons and a Minecraft 26.3 comparison sheet."""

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
SEED = 260301


@dataclass(frozen=True)
class Ration:
    name: str
    chinese: str
    english: str
    preview_label: str
    palette: dict[str, str]
    pixels: str
    grain_highlights: tuple[tuple[int, int], ...] = ()

    @property
    def item_id(self):
        return f"o1_{self.name}"


# Each character is one texel. Dots (including omitted trailing dots) are clear.
RATIONS = (
    Ration(
        "wotou", "窩窩頭", "Wotou", "Wotou",
        {"o": "#593911", "s": "#a5671e", "m": "#d39a35", "h": "#efbf58",
         "l": "#ffdc7a", "c": "#78471a"},
        # The bevel below the opening shows the thickness of the steamed dough.
        """
        .
        .
        ......ooo
        .....ollho
        ....ollhhmo
        ....olhhhmso
        ...olhhmmmso
        ...ohhmmmmmso
        ..ohhmmmmmmso
        ..ohmmmcccmmso
        .ohmmmccocmmsso
        .ommmmsccmscsso
        ..ossmmhmmssso
        ...oossssssoo
        .....oooooo
        .
        """,
    ),
    Ration(
        "millet_rice_bowl", "小米飯碗", "Millet Rice Bowl", "Millet rice bowl",
        {"o": "#49311e", "s": "#754726", "w": "#a16a37", "r": "#bd864d",
         "g": "#d69937", "m": "#ebba54", "h": "#f9d581", "l": "#ffe9aa"},
        """
        .
        .
        .
        ......oooo
        ....oohlmhoo
        ...olhhhmhlhro
        ..olhhmlhhhmgro
        .olhmmhhlmgggro
        .ormhhmmmmggrro
        .owrrrrrrrrrwso
        ..owwsssssswso
        ...owwwwwssso
        ....ossssssso
        .....ooooooo
        .
        .
        """,
        grain_highlights=((4, 6), (6, 5), (9, 6)),
    ),
    Ration(
        "roasted_sweet_potato", "烤紅薯", "Roasted Sweet Potato", "Roasted sweet potato",
        {"o": "#462334", "s": "#673049", "m": "#8f4257", "h": "#b55b65",
         "r": "#c67e38", "g": "#eda94c", "l": "#ffd77c"},
        """
        .
        .
        ..........ooo
        .........ollgo
        .......ohollgro
        ......ohhmoglro
        .....ohhmmorgro
        ....ohhhmmssoro
        ...ohhmmmsssooo
        ..ohhmmmmssoo
        ..ohmmhhmsoo
        .ohmmsmssoo
        .ommmsssoo
        .osssooo
        ..ooo
        .
        """,
    ),
    Ration(
        "sorghum_flatbread", "高粱餅", "Sorghum Flatbread", "Sorghum flatbread",
        {"o": "#512c24", "s": "#81452f", "b": "#a45a3c", "m": "#bd7751",
         "h": "#d7976b", "l": "#e6af83"},
        """
        .
        .
        .
        .
        .....oooooo
        ...oollhhhmoo
        ..olhhmhhhmmbo
        .olhhmmbhmmmmbo
        .ohhmmmmmbbmboo
        .ohmmmmhmbmboso
        ..obbhmmbbbosso
        ..oosoooooosso
        ....oosssssoo
        ......ooooo
        .
        .
        """,
    ),
    Ration(
        "yamato_ni_beef_can", "日軍牛肉大和煮罐頭", "Japanese Yamato-ni Beef Can", "Yamato-ni beef can",
        {"o": "#38352e", "s": "#6b6656", "m": "#999382", "h": "#c7c1ac",
         "l": "#e9e3cd", "p": "#e9cb87", "q": "#b9965e", "r": "#9d4535",
         "d": "#73372d"},
        # Closed tin with rolled seams and a two-color stock label with a cattle mark.
        """
        .
        .
        .....oooooo
        ...oolllhhhoo
        ..ohhmmmmmmhso
        ..omhhhhhmmsoo
        ..orrrrddddso
        ..opprppprqqso
        ..oppprrrpqqso
        ..opppprpqqqso
        ..orrrrrdddso
        ..ollhhhmmmsso
        ...oommmmssoo
        .....oooooo
        .
        .
        """,
    ),
    Ration(
        "kanmenpo", "乾麺麭（壓縮餅乾）", "Kanmenpo (Hardtack)", "Kanmenpo hardtack",
        {"o": "#62451f", "s": "#9a6b35", "b": "#b7844e", "m": "#d6a969",
         "h": "#eac189", "l": "#ffdaa0", "d": "#8b592d"},
        # Two small perforated biscuits, with the second partly tucked under the first.
        """
        .
        .
        .......ooooooo
        ......olllhhhmo
        .....olhdhhdmbo
        ....olhhmhmmbbo
        ....ohmmmmbbso
        ....ooooooosso
        ...olllhhhmoo
        ..olhdhhmdmbo
        .olhhmmmmmbbo
        .ohmmmmbbbso
        .osbbbbssso
        ..ooooooo
        .
        .
        """,
    ),
    Ration(
        "umeboshi_rice_ball", "梅乾飯糰", "Umeboshi Rice Ball", "Umeboshi rice ball",
        {"o": "#535150", "s": "#a4a19b", "m": "#c9c7bf", "h": "#e8e6dc",
         "l": "#fffcf1", "d": "#762d3d", "r": "#ae404c", "p": "#d56362"},
        """
        .
        .
        ......ooo
        .....ollmo
        .....olhhmo
        ....ollhhmso
        ...olhhddhmso
        ...olhdrprmso
        ..olhhdrddhmso
        ..olhhlhhdhmmso
        .olhhllhmhmmso
        .ohhmhhmhhmmso
        ..ommmhhmmssso
        ...oossssssso
        .....ooooooo
        .
        """,
        grain_highlights=((4, 8), (6, 11), (9, 10)),
    ),
    Ration(
        "nationalist_ration_bag", "國軍乾糧袋", "Nationalist Army Ration Bag", "Nationalist ration bag",
        {"o": "#403826", "s": "#6e6040", "m": "#978353", "h": "#b6a273",
         "l": "#d3bd8d", "t": "#e0c99b", "d": "#51442f"},
        # Khaki cloth with a pinched mouth, cord and a shaded side seam.
        """
        .
        .........o.oo
        ........ololmo
        ........ollhso
        .......oothso
        ......ohhddto
        .....olhmmooto
        ....olhhmmsooto
        ...olhhhmmmso
        ..olhhhmsmmso
        .olhhhmmmmmso
        .ohhhmmmmssdo
        .ohmmmmmssdo
        ..osssdddoo
        ...oooooo
        .
        """,
    ),
)


def draw_icon(ration):
    rows = ration.pixels.split()
    if len(rows) != SIZE or any(len(row) > SIZE for row in rows):
        raise ValueError(f"{ration.item_id}: pixel map must fit 16×16")

    palette = {key: tuple(bytes.fromhex(color[1:])) + (255,) for key, color in ration.palette.items()}
    icon = Image.new("RGBA", (SIZE, SIZE))
    for y, row in enumerate(rows):
        for x, texel in enumerate(row):
            if texel != ".":
                icon.putpixel((x, y), palette[texel])

    # Only accent an artist-selected grain. No random variation across the surface.
    if ration.grain_highlights:
        rng = random.Random(f"{SEED}:{ration.item_id}")
        icon.putpixel(rng.choice(ration.grain_highlights), palette["l"])
    return icon


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_items(icons):
    translations = {"zh_cn": {}, "en_us": {}}
    texture_dir = ASSETS / "textures/item"
    texture_dir.mkdir(parents=True, exist_ok=True)
    for ration, icon in zip(RATIONS, icons, strict=True):
        item_id = ration.item_id
        model = f"beatjap:item/{item_id}"
        icon.save(texture_dir / f"{item_id}.png")
        put_json(ASSETS / f"items/{item_id}.json", {"model": {"type": "minecraft:model", "model": model}})
        put_json(ASSETS / f"models/item/{item_id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": model},
        })
        translations["zh_cn"][f"item.beatjap.{item_id}"] = ration.chinese
        translations["en_us"][f"item.beatjap.{item_id}"] = ration.english
    put_json(WORKTREE / "_lang_fragment.json", translations)


def write_preview(icons, client_jar):
    refs = (
        ("bread", "Bread"),
        ("mushroom_stew", "Mushroom stew"),
        ("baked_potato", "Baked potato"),
        ("cookie", "Cookie"),
        ("book", "Book"),
    )
    entries = [(ration.preview_label, icon) for ration, icon in zip(RATIONS, icons, strict=True)]
    with ZipFile(client_jar) as archive:
        for name, label in refs:
            png = archive.read(f"assets/minecraft/textures/item/{name}.png")
            with Image.open(BytesIO(png)) as source:
                entries.append((label, source.convert("RGBA")))

    cell_width = 128
    left = 28
    group_gap = 20
    width = left + cell_width * len(entries) + group_gap + 16
    sheet = Image.new("RGB", (width, 236), "#eee9df")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=18)
    label_font = ImageFont.load_default(size=11)
    reference_x = left + cell_width * len(RATIONS) + group_gap

    draw.text((left + 6, 13), "O1  Wartime rations", font=title, fill="#382e25")
    draw.text((reference_x + 6, 13), "Minecraft 26.3", font=title, fill="#382e25")
    draw.line((reference_x - group_gap // 2, 14, reference_x - group_gap // 2, 221), fill="#c8bcaa")
    draw.text((8, 53), "1x", font=label_font, fill="#625345")
    draw.text((8, 124), "8x", font=label_font, fill="#625345")

    for index, (label, icon) in enumerate(entries):
        x = left + index * cell_width
        if index >= len(RATIONS):
            x += group_gap
        center = x + cell_width // 2
        sheet.paste(icon, (center - SIZE // 2, 50), icon)
        enlarged = icon.resize((SIZE * 8, SIZE * 8), Image.Resampling.NEAREST)
        sheet.paste(enlarged, (center - SIZE * 4, 76), enlarged)
        draw.text((center, 213), label, font=label_font, fill="#382e25", anchor="mt")

    path = WORKTREE / "_preview/gap_o1.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="path to the 26.3 client JAR")
    args = parser.parse_args()

    icons = [draw_icon(ration) for ration in RATIONS]
    write_preview(icons, args.client_jar)
    write_items(icons)


if __name__ == "__main__":
    main()
