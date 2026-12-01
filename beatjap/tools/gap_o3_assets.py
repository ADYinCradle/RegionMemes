"""Generate BeatJap's nine O3 inventory icons and a Minecraft 26.3 comparison sheet."""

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
SEED = 260303


@dataclass(frozen=True)
class Item:
    name: str
    chinese: str
    english: str
    preview_label: str
    palette: dict[str, str]
    pixels: str
    glints: tuple[tuple[int, int], ...] = ()

    @property
    def item_id(self):
        return f"o3_{self.name}"


ITEMS = (
    Item(
        "fabi", "法幣", "Fabi Banknote", "Fabi",
        {"o": "#5a2c32", "d": "#8f3f49", "m": "#b35e60", "s": "#d2867b",
         "p": "#efbc9e", "h": "#ffe0b4"},
        # 1936 Central Bank ¥1, red ink and Sun Yat-sen at left. NMH 05028.
        # https://collections.culture.tw/nmh_collectionsweb/Collection?GID=MFMXMYM6MLM2
        """
        .
        .
        .
        ...........oooo
        .......oooohhho
        ...oooohhhhddho
        .oohhdmmpppmdpo
        .ohdspdmppdddpo
        .ohdphdmphdpmdo
        .ohdmhdppppmdso
        .ohddmdppsssooo
        .opsssdssooo
        .oooooooo
        .
        .
        .
        """,
    ),
    Item(
        "border_region_currency", "邊區幣", "Border Region Coupon", "Guanghua coupon",
        {"o": "#64412e", "d": "#8d5235", "m": "#b4794c", "s": "#d3a268",
         "p": "#ebc98c", "h": "#ffe7ad", "r": "#a63635", "a": "#cb5a47"},
        # 1938 Guanghua 2 jiao, S3778. HISTORY_CHECK §D.13 adds the red seal.
        # The title and year are represented by bands above and below the village.
        # https://en.numista.com/457150
        """
        .
        ....ooooooo
        ...ohhhhhhpo
        ...ohddddmpo
        ...ohppphhpo
        ...ohpsphdpo
        ...ohsdsddpo
        ...ohdsmdspo
        ...ohmdmddpo
        ...ohspppppo
        ...ohppsarpo
        ...ohmpsrrpo
        ...ohddddspo
        ...oppssssso
        ....ooooooo
        .
        """,
    ),
    Item(
        "yuan_shikai_silver_dollar", "銀元（袁大頭）", "Yuan Shikai Silver Dollar", "Yuan Shikai dollar",
        {"o": "#3b424c", "d": "#596371", "s": "#788696",
         "m": "#9eacb5", "p": "#c5cfd0", "h": "#edf3ea"},
        # 1914 silver dollar obverse, with Yuan's left-facing bust. NMH 25651.
        # https://collections.culture.tw/nmh_collectionsweb/Collection?GID=M6M8M4MAMNM2
        """
        .
        ......oooo
        ....oohhhhoo
        ...ohppppppso
        ..ohpmsmsmspso
        ..opmspppsmpso
        .ohpmphpppsmpso
        .ohmmpdpppsmpsdo
        .ohmphppppsmpddo
        .opmmspppsmmpddo
        ..opmmsppsmpddo
        ..opsphpppsddo
        ...oppppsssdo
        ....oosssdoo
        ......oooo
        .
        """,
        glints=((6, 4), (7, 4)),
    ),
    Item(
        "japanese_military_yen", "日本軍票", "Japanese Military Yen Note", "Military yen",
        {"o": "#35332d", "d": "#4d4c44", "m": "#777568", "s": "#b2aa90",
         "p": "#d7caae", "h": "#f4e8c7", "r": "#9c4941"},
        # One yen with black ink, left phoenix and crest above the denomination.
        # https://tcmb.culture.tw/zh-tw/detail?id=107000030569&indexCode=MOCCOLLECTIONS
        """
        .
        .
        .
        .
        ..oooooooooooo
        .ohhhhhhhhhhhho
        .ohdddddpsdddpo
        .ohdmpsdshddhpo
        .ohdspddpsdhhso
        .ohmdsddphddhso
        .ohsrrddpsdhhpo
        .osrsmddddmrrso
        ..oooooooooooo
        .
        .
        .
        """,
    ),
    Item(
        "federal_reserve_note", "聯銀券", "Federal Reserve Bank of China Note", "Federal Reserve",
        {"o": "#3d4830", "d": "#5d6746", "m": "#818d60", "s": "#a8ad7c",
         "p": "#cbd0a1", "h": "#e8e3b3", "r": "#a15a4c"},
        # 1938 Pick J61 ¥1. Left dragon, red overprint and Confucius at right.
        # https://historicbanknotes.com/note/china-1-yuan-pj61-1938
        """
        .
        .
        .
        .oooo
        .ohhhoooo
        .ohhdmshhooooo
        .ohdhsdshhhhppo
        .ohdsddpdmssdpo
        .opdmmdhsdhmdpo
        .oppssshsdhddpo
        .opmrmddmshmdso
        .oooosdmmdmmdso
        .....oooosssso
        .........ooooo
        .
        .
        """,
    ),
    Item(
        "central_reserve_note", "中儲券", "Central Reserve Bank of China Note", "Central Reserve",
        {"o": "#4e3d59", "d": "#66506f", "m": "#896c90", "s": "#b49caf",
         "p": "#d6c6c4", "h": "#ede1ca", "g": "#b4b998", "r": "#a45c66"},
        # 1940-dated purple J9 ¥1, Sun's portrait and the mausoleum.
        # https://archivesinternational.auctioneersvault.com/catalog/Archivessale103/AIAAuction103.pdf#page=24
        # https://www.bok.or.kr/museum/singl/crrncySearch/view.do?crrncySn=7154&menuNo=700127
        """
        .
        .
        .
        .
        .........oooooo
        ....ooooohhhhho
        .ooohhhddmmddpo
        .ohdmppggdhmdpo
        .ohdhmdgdmhdspo
        .ohdhddgddmdsso
        .opdmddmmgsoooo
        .opssrsssoo
        .oooooooo
        .
        .
        .
        """,
    ),
    Item(
        "wax_sealed_letter", "蠟封密信", "Wax-Sealed Letter", "Wax-sealed letter",
        {"o": "#64482f", "d": "#a87547", "s": "#c89b64", "p": "#e9c68f",
         "h": "#ffe3aa", "r": "#a83338", "a": "#d85a51", "m": "#742939"},
        """
        .
        .
        .
        ............oo
        ........oooohho
        ....oooohhhshpo
        .ooohhhhhsdpppo
        .ophsphhdspphpo
        .oppddsaarrppso
        .opppprarrmppso
        .oppssrmrrmssoo
        ..opspsmmsooo
        ..opsssooo
        ...oooo
        .
        .
        """,
    ),
    Item(
        "hand_drawn_defense_map", "手繪布防圖", "Hand-Drawn Defense Map", "Defense map",
        {"o": "#64523d", "d": "#997d57", "p": "#e7d1a2", "h": "#fae7bb",
         "s": "#c9b282", "g": "#777b50", "b": "#618a8b", "r": "#ad4e40"},
        """
        .
        ..ooooo...ooo
        .ohhhhpooohhho
        .ohpgpdpphpphpo
        .ohgggdgbhppgpo
        .ohghhdgbhpgpso
        .ohpppdppbpggso
        .oppgpdppbhprso
        .ophbbdbbhprpso
        .obbppbppgprrso
        .ospppdpppggpso
        ..oospsppppsso
        ....oossooosso
        ......oo...oo
        .
        .
        """,
    ),
    Item(
        "field_compass", "指北針", "Field Compass", "Field compass",
        {"o": "#433929", "d": "#765830", "s": "#b08448", "h": "#e4be76",
         "t": "#fff0ae", "k": "#303e43", "p": "#4e5d5d", "w": "#dedec1",
         "r": "#c84341", "a": "#ed6860"},
        # Brass case, lanyard eye, cardinal ticks, and a two-tone needle.
        """
        .
        ......oooo
        ......ohto
        ....oohdhsoo
        ...ohhhtshhso
        ..ohhkpwkkphso
        .ohhkpkkkakhsdo
        .ohkppkkaarpsdo
        .otwkpparakkwdo
        .ohkppwrrkkksdo
        .ohkpwwkkppksdo
        ..ohwkwwpkkhdo
        ..osshkkkhsdo
        ...oodsssdoo
        .....ooooo
        .
        """,
        glints=((5, 4), (6, 4)),
    ),
)

VANILLA_ITEMS = (
    ("bread", "Bread"),
    ("cookie", "Cookie"),
    ("mushroom_stew", "Stew"),
    ("honey_bottle", "Honey bottle"),
    ("golden_carrot", "Golden carrot"),
    ("paper", "Paper"),
    ("book", "Book"),
    ("compass_16", "Compass"),
)


def draw_icon(item):
    rows = item.pixels.split()
    if len(rows) != SIZE or any(len(row) > SIZE for row in rows):
        raise ValueError(f"{item.item_id}: pixel map must fit 16×16")
    colors = {symbol: tuple(bytes.fromhex(color[1:])) + (255,)
              for symbol, color in item.palette.items()}
    icon = Image.new("RGBA", (SIZE, SIZE))
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel != ".":
                icon.putpixel((x, y), colors[pixel])
    if item.glints:
        # Limit seeded variation to one point on the lit metal.
        rng = random.Random(f"{SEED}:{item.item_id}")
        icon.putpixel(rng.choice(item.glints), colors.get("t", colors["h"]))
    return icon


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def write_assets(icons):
    translations = {"zh_cn": {}, "en_us": {}}
    texture_dir = ASSETS / "textures/item"
    texture_dir.mkdir(parents=True, exist_ok=True)
    for item, icon in zip(ITEMS, icons, strict=True):
        model = f"beatjap:item/{item.item_id}"
        icon.save(texture_dir / f"{item.item_id}.png")
        write_json(ASSETS / f"items/{item.item_id}.json", {
            "model": {"type": "minecraft:model", "model": model},
        })
        write_json(ASSETS / f"models/item/{item.item_id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": model},
        })
        translations["zh_cn"][f"item.beatjap.{item.item_id}"] = item.chinese
        translations["en_us"][f"item.beatjap.{item.item_id}"] = item.english
    write_json(WORKTREE / "_lang_fragment.json", translations)


def vanilla_icons(client_jar):
    with ZipFile(client_jar) as archive:
        for name, label in VANILLA_ITEMS:
            png = archive.read(f"assets/minecraft/textures/item/{name}.png")
            with Image.open(BytesIO(png)) as source:
                yield label, source.convert("RGBA")


def paste_icon(sheet, icon, center, top, scale):
    scaled = icon.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    sheet.paste(scaled, (center - scaled.width // 2, top), scaled)


def write_preview(icons, references):
    cell_width = 132
    left = 37
    reference_x = left + cell_width * len(ITEMS) + 18
    sheet = Image.new("RGB", (reference_x + 343, 263), "#ebe6da")
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.load_default(size=20)
    label_font = ImageFont.load_default(size=12)
    ink = "#312b24"
    quiet_ink = "#6b5d4f"
    tile = "#d9d1c0"

    draw.text((left + 3, 15), "O3  |  Currency & Intelligence", font=heading, fill=ink)
    draw.text((reference_x, 15), "Minecraft 26.3", font=heading, fill=ink)
    draw.line((reference_x - 11, 15, reference_x - 11, 244), fill="#c7bca9")
    draw.text((29, 64), "1x", font=label_font, fill=quiet_ink, anchor="rm")
    draw.text((29, 145), "8x", font=label_font, fill=quiet_ink, anchor="rm")
    draw.text((reference_x + 328, 28), "4x", font=label_font, fill=quiet_ink, anchor="rm")

    for index, (item, icon) in enumerate(zip(ITEMS, icons, strict=True)):
        center = left + index * cell_width + cell_width // 2
        draw.rectangle((center - 10, 54, center + 9, 73), fill=tile)
        paste_icon(sheet, icon, center, 56, 1)
        draw.rectangle((center - 64, 83, center + 63, 210), fill=tile)
        paste_icon(sheet, icon, center, 83, 8)
        draw.text((center, 222), item.preview_label, font=label_font, fill=ink, anchor="mt")

    for index, (label, icon) in enumerate(references):
        center = reference_x + 39 + (index % 4) * 83
        top = 54 + (index // 4) * 102
        draw.rectangle((center - 32, top, center + 31, top + 63), fill=tile)
        paste_icon(sheet, icon, center, top, 4)
        draw.text((center, top + 70), label, font=label_font, fill=ink, anchor="mt")

    path = WORKTREE / "_preview/gap_o3.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="path to the Minecraft 26.3 client JAR")
    args = parser.parse_args()
    icons = [draw_icon(item) for item in ITEMS]
    references = list(vanilla_icons(args.client_jar))
    write_assets(icons)
    write_preview(icons, references)


if __name__ == "__main__":
    main()
