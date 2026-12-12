"""生成七件大型阵位及九二式缴获涂装的物品资源和对照图。"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"

# 对照 geo/vehicle 的轮廓手绘，沿用实体图集与首批物品的卡其、木色和冷灰。
# 每格一像素，句点留空。无随机采样。
PALETTE = {
    "e": "171f24", "d": "272e31", "u": "393d3e", "f": "595f5e",
    "s": "414e56", "t": "627984", "l": "94abb2", "w": "d8e7dc",
    "K": "50503c", "k": "747046", "y": "958d5a", "o": "c4bd92", "H": "d9d0a8",
    "b": "61492a", "r": "927247", "m": "c1945a",
    "i": "414b34", "g": "596145", "v": "798453", "j": "b4be7f",
}

# 1 至 5 是两版之间换色的区域，缴获版只供同一物品切换显示。
TYPE92 = """
    ................
    ................
    .....dddd.......
    ...dd12oyd..ddd.
    ...d325yyd.doykd
    ...d244yydd2yeed
    ..ddyyykd4kkkKd.
    ..dKkyykdkKddd..
    .ddKkddddKdyrd..
    doyydmmmrddkbd..
    dKddmbKKbrdkbd..
    ..ddrmHyrbddd...
    ddydr.bb.rd.....
    dkkddrrrbd......
    dd...dddd.......
    ................
"""

ICONS = {
    "type92_infantry_gun": TYPE92.translate(str.maketrans("12345", "HoHyo")),
    "type92_infantry_gun_balu": TYPE92.translate(str.maketrans("12345", "llwtt")),
    "type41_mountain_gun": """
        ................
        .............dd.
        ............dHyd
        ..........ddykKd
        .....dd..doykdd.
        ....dHoddyyKdd..
        ...dHoydykKoyd..
        ..dkyydkkoykd...
        ..dKkdddkkdd....
        ...ddmmmddyrd...
        ...dmbKbrddbd...
        .dddrmHyrddd....
        dykdr.b.bd......
        dkkddrrrd.......
        dd...ddd........
        ................
    """,
    "bofors_75mm_mountain_gun": """
        ................
        ................
        ...ddd..........
        ...djjd......dd.
        ...djvvd....dltd
        ....dvvgd.ddvgdd
        ..dddvvgddvgdd..
        ..djgdvvvgidd...
        ..diddddigvgid..
        ...djvvvddvgid..
        ..dvgigigddid...
        .ddgvjjvgddd....
        djgg.ii.gd......
        dgidgggid.......
        dd..dddd........
        ................
    """,
    "type94_37mm_at_gun": """
        ................
        ................
        .....ddd........
        ...ddHoyd.......
        ...dHoykd....dd.
        ...doyykdddddoyd
        ..ddyyyddoyykdd.
        .ddkkkkykKddd...
        doyyydddKKdyrd..
        dKdddoyyddkkbd..
        ..ddykkKkdddd...
        ddydkyoykd......
        dykdk.K.Kd......
        dkdddykkd.......
        dd...ddd........
        ................
    """,
    "pak36": """
        ................
        ................
        ................
        ...dddd.........
        ..dwlttd........
        ...dlltsd....dd.
        ...dttssddddlttd
        ..dddstllttssdd.
        ddltsseeessddd..
        dssddefffedstd..
        dd..eflttueue...
        ..ddeutwluee....
        ddlteusttue.....
        dtssseuuue......
        ddd...eee.......
        ................
    """,
    "type96_150mm_howitzer": """
        .............dd.
        ............doyd
        ...........doyed
        ..........doykKd
        ......ddddoykkd.
        ..ddddHodykkyd..
        .dHooyydykkyd...
        .dykkkykkkyd....
        ..dKKddddKdyd...
        .ddddmmmrddkbd..
        doydmbKKbrdkbd..
        dKddrmHyrbddd...
        ..ddr.bb.rd.....
        doyydrrrbd......
        dkKdddddd.......
        dd..............
    """,
    "sfh18": """
        ................
        ................
        .............dd.
        ...........ddltd
        .........ddlttsd
        ....dddddlttddd.
        ..ddwllttsdd....
        .dlttttsssltd...
        .dtssseeessdd...
        ..dddefffedue...
        ddtteflstuee....
        dssseutllue.....
        ..ddeustsue.....
        dlltseuuue......
        dtssd.eee.......
        dd..............
    """,
}


def sprite(art):
    image = Image.new("RGBA", (16, 16))
    for y, row in enumerate(art.split()):
        for x, symbol in enumerate(row):
            if symbol != ".":
                image.putpixel((x, y), tuple(bytes.fromhex(PALETTE[symbol])))
    return image


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def first_batch():
    # 首批四件立体物品按原 GUI 变换绘制，只用于预览。
    heavy = run_path(str(TOOLS / "heavy_assets.py"))
    renderer = heavy["renderer"]
    images = []
    for key in ("maxim_type24", "type92_hmg", "mortar_82", "type89_discharger"):
        item = read_json(ASSETS / f"models/item/{key}.json")
        gui = item["display"]["gui"]
        model = item if "elements" in item else read_json(ASSETS / f"models/block/{key}.json")
        faces = []
        for element in model["elements"]:
            points = [heavy["gui_point"](p, gui["rotation"]) for p in renderer["corners"](element)]
            for side, face in element["faces"].items():
                vertices = tuple(points[i] for i in renderer["FACE_CORNERS"][side])
                tile = renderer["material"](model["textures"]["materials"], tuple(face["uv"]), side, 0)
                faces.append((vertices, tile))
        tx, ty, _ = gui["translation"]
        scale = gui["scale"][0]
        images.append(heavy["render"](faces, (16, 16), scale, (-tx / scale, ty / scale)))
    for key in ("barrel_projector", "shell_37mm", "shell_standard", "shell_heavy"):
        with Image.open(ASSETS / f"textures/item/{key}.png") as image:
            images.append(image.convert("RGBA"))
    return images


def preview(images, names):
    sheet = Image.new("RGB", (1248, 796), "#eae8de")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("msyhbd.ttc", 26)
    label = ImageFont.truetype("msyhbd.ttc", 18)
    caption = ImageFont.truetype("msyh.ttc", 15)
    mono = ImageFont.truetype("consola.ttf", 15)
    ink = "#283832"
    paper = "#f9f7ee"
    gray = "#8b8b8b"

    def paste(image, x, y, scale):
        size = 16 * scale
        enlarged = image.resize((size, size), Image.Resampling.NEAREST)
        sheet.paste(enlarged, (x, y), enlarged)

    def slot(image, x, y, scale, color):
        edge = 18 * scale - 1
        draw.rectangle((x, y, x + edge, y + edge), fill="#ffffff")
        draw.rectangle((x, y, x + edge - scale, y + edge - scale), fill="#252a29")
        draw.rectangle((x + scale, y + scale, x + edge - scale, y + edge - scale), fill=color)
        paste(image, x + scale, y + scale, scale)

    prior = first_batch()
    draw.rectangle((0, 0, 1247, 87), fill=ink)
    draw.text((30, 25), "大型阵位收起图标", font=title, anchor="lm", fill=paper)
    draw.text((31, 60), "七件物品  /  八种外观      局部放大 10×      深浅槽 4×", font=caption,
              anchor="lm", fill="#bfccba")
    draw.text((891, 43), "物品栏原大  1×", font=caption, anchor="rm", fill=paper)
    groups = (list(images.values()), prior[:5], prior[5:])
    x = 911
    for group in groups:
        for image in group:
            slot(image, x, 34, 1, gray)
            x += 18
        x += 10

    for n, (key, image) in enumerate(images.items()):
        x, y = 24 + n % 4 * 303, 108 + n // 4 * 264
        draw.rectangle((x, y, x + 290, y + 251), fill=paper)
        draw.text((x + 17, y + 24), names[f"item.beatjapgun.{key}"],
                  font=label, anchor="lm", fill=ink)
        draw.text((x + 17, y + 50), key, font=mono, anchor="lm", fill="#59685f")
        draw.line((x + 17, y + 67, x + 273, y + 67), fill="#d9dbcf")
        paste(image, x + 17, y + 77, 10)
        slot(image, x + 201, y + 81, 4, "#c5c6bd")
        slot(image, x + 201, y + 163, 4, "#444848")

    draw.rectangle((0, 644, 1247, 795), fill="#354840")
    x = 24
    for heading, group in zip(("大型阵位  4×", "首批阵位  4×", "既有炮弹  4×"), groups):
        draw.text((x, 671), heading, font=caption, anchor="lm", fill=paper)
        for image in group:
            slot(image, x, 698, 4, gray)
            x += 72
        x += 24
    path = ROOT / "_preview/art-emplaced-icons.png"
    path.parent.mkdir(exist_ok=True)
    sheet.save(path)


def main():
    images = {}
    for key, art in ICONS.items():
        image = sprite(art)
        images[key] = image
        image.save(ASSETS / f"textures/item/{key}.png")
        resource = f"beatjapgun:item/{key}"
        write_json(ASSETS / f"models/item/{key}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": resource},
        })
        write_json(ASSETS / f"items/{key}.json", {
            "model": {"type": "minecraft:model", "model": resource},
        })

    names = {}
    for locale in ("zh_cn", "en_us"):
        lang = read_json(ASSETS / f"lang/{locale}.json")
        names[locale] = {
            f"item.beatjapgun.{key}": lang[f"entity.beatjapgun.{key}"] for key in ICONS
        }
    write_json(ROOT / "_lang_fragment.json", names)
    preview(images, names["zh_cn"])


if __name__ == "__main__":
    main()
