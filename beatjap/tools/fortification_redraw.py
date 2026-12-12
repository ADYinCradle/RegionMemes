"""Redraw four fortifications. Run after fortification_assets.py, with Python -I and Pillow.

The original generator remains the source for the comparison and the unchanged
blockstates. This pass only writes the four blocks' textures and block models.
"""
import math
import os
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
BASE = run_path(str(TOOLS / "fortification_assets.py"))
ASSETS = BASE["ASSETS"]
face, box, model = BASE["face"], BASE["box"], BASE["model"]
CLIENT = (Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
          / "caches/neoformruntime/artifacts/minecraft_26.3_client.jar")


def palette(keys, colors):
    return {key: tuple(bytes.fromhex(color)) for key, color in zip(keys, colors.split(), strict=True)}


def paint(image, colors, rows, left=0, top=0):
    for y, row in enumerate(rows.split()):
        for x, key in enumerate(row):
            if key != ".":
                image.putpixel((left + x, top + y), colors[key])


def tile(colors, rows):
    image = Image.new("RGB", (16, 16), colors["0"])
    paint(image, colors, rows)
    return image


IRON = palette("ijklm", "252328 3c3b40 53555a 787b7c bcb9a7")
CRATE = {
    **IRON,
    **palette("01234567", "30291e 4c442b 5a5531 6c6a3b 80804a 939356 a5a45e bfb574"),
    **palette("abcde", "503821 76512d 956c39 b78b4f d3aa65"),
    **palette("XYZ", "daac5b f1cf79 fff0ba"),
}


def crate():
    # Both faces keep the lid seam and cleats aligned when crates are stacked.
    front = tile(CRATE, """
        1666655556665551
        1544444554444441
        1433344444433331
        1223333322333321
        0000000000000000
        1222221222212221
        1433334443333341
        1333333333333331
        1222222222222221
        1433333333333341
        1333333333333331
        1333333333333331
        1222212222212221
        1445544445554431
        1333332233333321
        0111111111111110
    """)
    # Stencilled case mark remains legible even if the player cannot see the lid.
    paint(front, CRATE, """
        Z..Z..Z.
        Z..Z..Z.
        ZY.ZY.ZY
        YY.YY.YY
        YX.YX.YX
        ZZ.ZZ.ZZ
    """, 4, 6)
    side = tile(CRATE, """
        1666665555566661
        1544444454444441
        1444433344444331
        1333333333333331
        0000000000000000
        1222211222222221
        1554444444455541
        1334444433344441
        1222222222222221
        1444455444445541
        1344444333334431
        1333223333333331
        1222222222222221
        1444455544444441
        1333344444333321
        0111111111111110
    """)
    paint(side, CRATE, """
        jkiiiikj
        lmlkkkml
        iki00iki
        .kilklk.
        ..iiii..
    """, 4, 6)
    lid = tile(CRATE, """
        1444443333344441
        1555544555555541
        1444444444344441
        1222233333222221
        1555555666555551
        1444444444444441
        1443344444443331
        1222222222222221
        1555555555555551
        1444444444444441
        1444444444444441
        1222222222222221
        1555444554555551
        1444444444444441
        1444333444444331
        1333333333333331
    """)
    paint(lid, CRATE, """
        ZYY.ZYZ
        Y.Y...Y
        Y.Y..Y.
        Y.Y..Y.
        YYX..X.
    """, 5, 5)
    for x in (1, 12):
        for image in (front, side, lid):
            paint(image, CRATE, """
                edb
                dcb
                ccb
                dcb
                bca
                dcb
                dcb
                ccb
                cbb
                dcb
                dcb
                ccb
                dcb
                dcb
                cbb
                baa
            """, x)
        paint(front, CRATE, "lkj kmj jki iki lkj jmi .i.", x)
        paint(front, CRATE, "lkj jmi iji", x, 13)
        paint(side, CRATE, ".k. .m. ... ... aaa", x)
        paint(side, CRATE, ".j. .m.", x, 13)
        for y in (0, 13):
            paint(lid, CRATE, "klj jmi jji", x, y)
    textures = {"front": front, "side": side, "lid": lid}
    # Keep a full, opaque cube for adjacent block face culling.
    part = box([0, 0, 0], [16, 16, 16], "side")
    for side in part["faces"]:
        slot = {"up": "lid", "down": "side", "north": "front", "south": "front"}.get(side, "side")
        part["faces"][side] = {**face(slot), "cullface": side}
    return textures, [part]


def obstacle():
    wood = {
        **IRON,
        **palette("0123456789", "382518 523522 684626 7c5631 946734 a77a43 bb8e50 d0a664 e7c27e ffdb96"),
    }
    # Vertical strips sample three pixels across each post, with different bark
    # streaks on the adjacent faces. Light stripped wood continues onto the tips.
    stake = tile(wood, """
        8788788778788788
        7677867678777767
        6756756657665756
        4654764665565656
        4533653454653645
        3523424352434523
        3423424332433423
        2312313231323312
        2312313221333312
        3423424322433423
        3412434332433423
        2412434232423413
        2513534242423413
        3513434232432413
        3423424322432412
        2312313211321311
    """)
    beam = tile(wood, """
        4554445444544443
        3443333344433332
        2332223223332222
        1221211122221111
        3455544444555344
        2334433333233333
        2233222212222232
        1110112211111111
        5554434444455544
        4433334443333433
        3223323332233222
        1111111112111111
        4555444455555444
        3343333333444433
        2322223333222322
        1111112111111111
    """)
    end = tile(wood, """
        2442323533577654
        4653354445688765
        3542344534577654
        1321232332456543
        0111011101110111
        8965896589658965
        6754675467546754
        3232323232323232
        7865786578657865
        5643564356435643
        1110111011101110
        8978787878787897
        7867686767676786
        6756575656565675
        4565456545654565
        3443344334433443
    """)
    parts = [box([0, 6, 6], [16, 10, 10], "beam", {
        "north": face("beam", [0, 0, 16, 4]), "south": face("beam", [0, 4, 16, 8]),
        "up": face("beam", [0, 8, 16, 12]), "down": face("beam", [0, 12, 16, 16]),
        "east": face("end", [0, 0, 4, 4]), "west": face("end", [0, 0, 4, 4]),
    })]
    for x in (3.5, 12.5):
        # One binding encircles the exposed end of the crossbar at each pair.
        knot = 1.4 if x < 8 else 14.6
        lashing = box([knot - 1, 5.6, 5.6], [knot + 1, 10.4, 10.4], "end")
        lashing["faces"] = {s: face("end", [0, 4, 3, 11]) for s in BASE["FACES"]}
        for side in ("north", "south", "up", "down"):
            lashing["faces"][side]["rotation"] = 90
        parts.append(lashing)
        for sign in (-1, 1):
            center = x - sign * .5
            rotation = {"origin": [center, 8, 8], "axis": "x", "angle": sign * 41}
            # The lower outside corner rests on y=0 after the tilt.
            for bottom, top, width in ((-1.296, 16, 3), (16, 18, 1.5)):
                r = width / 2
                part = box([center - r, bottom, 8 - r], [center + r, top, 8 + r], "stake")
                part["rotation"] = rotation
                for i, side in enumerate(BASE["SIDES"]):
                    u = i * 3 + (3 if sign > 0 else 0)
                    part["faces"][side] = (face("stake", [u, 0, u + 3, 16]) if width == 3
                                           else face("end", [u, 11, u + 2, 14]))
                part["faces"]["up"] = face("end", [10, 0, 13, 3])
                part["faces"]["down"] = face("end", [4, 0, 7, 3])
                parts.append(part)
    return {"stake": stake, "beam": beam, "end": end}, parts


def hatch():
    colors = {
        **IRON,
        **palette("01234567", "301f19 4b2d1d 633d24 794e2d 915e35 a87542 c08d50 dba960"),
    }
    panel = tile(colors, """
        1222222222222221
        2565155641566542
        2544145541545542
        2444144541455442
        2454135441445442
        2455135441445342
        2344144541444342
        2344144541544342
        2444145441545442
        2544145431445442
        2544144531444352
        2444155531444452
        2434155431544452
        2434144431545442
        2333133431334332
        1111111111111111
    """)
    # Dark pixels under the raised strap hinges double as their underside.
    for x in (2, 11):
        paint(panel, colors, """
            kkj
            lmk
            iii
            jkj
            lmk
            jkj
            .i.
        """, x)
    paint(panel, colors, """
        .1111.
        .jkkj.
        .liil.
        .l11l.
        .jllj.
        .1111.
    """, 5, 8)
    edge = tile(colors, """
        lklmkljlkjjikkjj
        kjkljkiikkiikkjk
        ijjikiiiiikjijij
        lmlkkjjiilmklmlk
        jkjjjiikjjkjjkjj
        jmjlkjjiiiikkjlk
        iiiiiiiiiiiiiiii
        2232123321333322
        5544355443544355
        4344354443445354
        2111111111111112
        5555444455554455
        3222333322233332
        4556654555544554
        3444433444334443
        1222111222221111
    """)
    return {"panel": panel, "edge": edge}


def hatch_parts(height=0, opened=False):
    # Work in lid-local coordinates. v=0 is the hinge along the south edge;
    # in the open variant this same edge sits at the foot of the upright panel.
    parts = []

    def plate(x0, v0, x1, v1, low, high, material, uv, rim):
        if opened:
            part = box([x0, v0, 13 + low], [x1, v1, 13 + high], "edge")
            front, back = "south", "north"
        else:
            part = box([x0, height + low, 16 - v1], [x1, height + high, 16 - v0], "edge")
            front, back = "up", "down"
        part["faces"] = {s: face("edge", rim) for s in BASE["FACES"]}
        u, v, right, bottom = uv
        part["faces"][front] = face(material, [u, bottom, right, v])
        part["faces"][back] = face(material, uv if not opened else [right, bottom, u, v])
        if opened:
            for s in ("east", "west"):
                part["faces"][s]["rotation"] = 90
        parts.append(part)

    plate(0, 0, 16, 16, 0, 2.5, "panel", [0, 0, 16, 16], [0, 13, 16, 16])
    for x in (2, 11):
        plate(x, 0, x + 3, 6, 2.5, 3, "edge", [0, 0, 3, 6], [3, 4, 6, 5])
    plate(6, 9, 10, 10, 2.5, 3, "edge", [9, 3, 13, 4], [1, 1, 5, 2])
    for x in (6, 9):
        plate(x, 10, x + 1, 12, 2.5, 3, "edge", [0, 0, 1, 2], [0, 1, 1, 3])
    plate(6, 12, 10, 13, 2.5, 3, "edge", [0, 3, 4, 4], [2, 0, 6, 1])
    return parts


def radio():
    colors = {
        **IRON,
        **palette("0123456789", "211516 391e19 55271c 703322 8d4429 a65935 c47443 e39757 eeb85d ffdc8b"),
        **palette("abcd", "213338 34605c 6caba0 c3ead1"),
        "r": (248, 90, 35),
    }
    # Top veneer and end panels, cropped to their own UVs instead of stretched.
    cabinet = tile(colors, """
        2333333333333332
        3555555666555543
        3544444555444453
        3445544444443453
        3544455554434453
        3544334444455453
        3544444445554453
        3455544444444553
        3555555666555543
        2444443334444432
        1455544445533221
        1444443334433331
        1433333444443331
        1333444433334431
        1333333334333331
        1222222222222221
    """)
    # The two rows of frequency marks share a single red cursor. The lower
    # half of this tile supplies the vented back and the two dial faces.
    panel = tile(colors, """
        3455555555555543
        4577777736666643
        468585872acrac43
        467474672cbrbc43
        4685858728998843
        4674746721001043
        4476666521001043
        3222222222222223
        3111111111111113
        3244444434444423
        3202020202020423
        3232323232323423
        3233334443333423
        3202020202020423
        3232323232323423
        3111111111111113
    """)
    # Give the speaker a dark reveal. The gold lattice picks up the rim light.
    paint(panel, colors, """
        .77777.
        7181817
        7717177
        7171717
        7616167
        .55555.
    """, 2, 1)
    paint(panel, colors, "kj jj ji", 0, 8)
    paint(panel, colors, "8l li", 0, 14)
    paint(panel, colors, "l9 il", 14, 14)
    parts = []
    for x in (2, 12):
        foot = box([x, 0, 4], [x + 2, .75, 12], "cabinet")
        foot["faces"] = dict.fromkeys(BASE["FACES"], face("cabinet", [2, 15, 4, 16]))
        parts.append(foot)
    for y0, y1, row in ((.75, 1.5, 0), (9.5, 10.5, 8)):
        trim = box([.75, y0, 3], [15.25, y1, 13], "cabinet")
        trim["faces"] = {side: face("cabinet", [0, row, 16, row + 2] if side in BASE["SIDES"]
                                    else [0, 0, 16, 10]) for side in BASE["FACES"]}
        parts.append(trim)
    case = box([1, 1.5, 3.5], [15, 9.5, 12.5], "cabinet", {
        "south": face("front", [1, 0, 15, 8]), "north": face("front", [2, 8, 14, 16]),
        "east": face("cabinet", [1, 10, 10, 16]), "west": face("cabinet", [5, 10, 14, 16]),
        "up": face("cabinet", [1, 0, 15, 9]), "down": face("cabinet", [1, 0, 15, 9]),
    })
    parts.append(case)
    for x, u in ((9, 0), (12, 14)):
        knob = box([x, 2.5, 12.5], [x + 2, 4.5, 13.5], "front")
        knob["faces"] = {s: face("front", [0, 9, 2, 11]) for s in BASE["FACES"]}
        knob["faces"]["south"] = face("front", [u, 14, u + 2, 16])
        parts.append(knob)
    return {"cabinet": cabinet, "front": panel}, parts


def assets():
    tiles, models = {}, {}
    for name, make in (("ammo_crate", crate), ("cheval_de_frise", obstacle), ("radio", radio)):
        textures, parts = make()
        names = {k: name + "_" + ("case" if k == "cabinet" else k) for k in textures}
        tiles.update({names[k]: image for k, image in textures.items()})
        models[name] = model(names, parts)
    models["radio"]["display"] = BASE["radio_model"]()["display"]
    textures = hatch()
    names = {k: "tunnel_hatch_" + k for k in textures}
    tiles.update({names[k]: image for k, image in textures.items()})
    for suffix, parts in (("", hatch_parts()), ("_top", hatch_parts(13)), ("_open", hatch_parts(opened=True))):
        models["tunnel_hatch" + suffix] = model(names, parts)
    return tiles, models


# Offline preview. Reuse the same model reader, face winding and UV sampler as
# the existing farm doors and fort fittings. No vanilla art goes into the mod.
FARM = run_path(str(TOOLS / "farm_door_assets.py"))
Preview = run_path(str(TOOLS / "fort_fitting_assets.py"))["Preview"]


def render(stage, size, paper, yaw, pitch, ground=0, span=0):
    sine, cosine = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    rise, height = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))

    def project(x, y, z):
        depth = x * sine + z * cosine
        return x * cosine - z * sine, rise * depth - height * y, height * depth + rise * y

    def quad(points):
        p, q, r = points
        return p, q, tuple(a + b - c for a, b, c in zip(q, r, p)), r

    projected = [[project(*point) for point in f.points] for f in stage.faces]
    xs, ys, _ = zip(*(p for points in projected for p in quad(points)))
    width, rows = size
    scale = min((width - 22) / max(span, max(xs) - min(xs)), (rows - 20) / (max(ys) - min(ys)))
    dx = (width - scale * (min(xs) + max(xs))) / 2
    dy = (rows - scale * (min(ys) + max(ys))) / 2

    def screen(p):
        return p[0] * scale + dx, p[1] * scale + dy, p[2]

    image = Image.new("RGB", size, paper)
    depths = [-math.inf] * (width * rows)
    for i, (surface, points) in enumerate(zip(stage.faces, projected)):
        if i == ground:
            # Short contact shadows on the ground plane only.
            mask = Image.new("L", size)
            draw = ImageDraw.Draw(mask)
            for item in stage.faces[ground:]:
                corners = [screen(project(x + y * .25, 0, z - y * .14))[:2]
                           for x, y, z in quad(item.points)]
                draw.polygon(corners, 72 if ground else 39)
            image.paste("#251f24", mask=mask.filter(ImageFilter.GaussianBlur(2 if ground else 4)))
        FARM["paint_face"](image.load(), size, depths, {}, list(map(screen, points)), surface)
    return image


def chest(stage, x, z):
    skin = FARM["vanilla_image"](stage.jar, "entity/chest/normal")

    def piece(left, bottom, back, w, h, d, u, v):
        front = (u + d, v + d, u + d + w, v + d + h)
        end = (u, v + d, u + d, v + d + h)
        lid = (u + d + w, v, u + d + 2 * w, v + d)
        sides = {s: skin.crop(lid if s in ("up", "down") else end if s in ("east", "west") else front)
                 .transpose(Image.Transpose.FLIP_TOP_BOTTOM) for s in BASE["FACES"]}
        stage.box(x + left / 16, bottom / 16, z + back / 16, w / 16, h / 16, d / 16, sides)

    piece(1, 0, 1, 14, 10, 14, 0, 19)
    piece(1, 10, 1, 14, 4, 14, 0, 0)
    piece(7, 8, 15, 2, 4, 1, 0, 0)


def meadow(view, size, paper):
    stage = view.stage()
    tiles = FARM["load_scene_tiles"](view.jar, {})
    grass = {s: tiles["grass_block_side"] for s in BASE["FACES"]}
    grass["up"] = tiles["grass_block_top"]
    grass["down"] = tiles["dirt"]
    for x, (lo, hi) in enumerate(((2, 4), (1, 4), (0, 4), (0, 3), (0, 3),
                                 (-1, 4), (-1, 2), (-2, 2), (-2, 1), (-1, 0))):
        for z in range(lo, hi + 1):
            if (x, z) == (4, 3):
                stage.box(x, -.56, z, 1, .08, 1, dict.fromkeys(BASE["FACES"],
                          Image.new("RGBA", (16, 16), "#231a19")))
                continue
            stage.box(x, -.56, z, 1, .56, 1, grass, side_uv=(0, 0, 16, 9))
    stage.box(4, -.56, 4, 1, .56, 1, grass, side_uv=(0, 0, 16, 9))
    ground = len(stage.faces)
    view.vanilla(stage, "barrel", (0, 0, 3))
    view.block(stage, "ammo_crate", (1, 0, 4))
    view.vanilla(stage, "crafting_table", (2, 0, 2))
    view.block(stage, "radio", (2, 1, 2), "facing=south")
    chest(stage, 3, 3)
    view.block(stage, "tunnel_hatch", (4, 0, 3), "facing=south,half=bottom,open=true")
    view.steve(stage, 5.25, 1.65)
    view.block(stage, "cheval_de_frise", (6, 0, 2))
    for x in (6, 7, 8):
        view.vanilla(stage, "oak_fence_post", (x, 0, 0))
        for yaw in ([90] if x == 6 else [270] if x == 8 else [90, 270]):
            view.place(stage, {"model": "minecraft:block/oak_fence_side", "y": yaw}, (x, 0, 0))
    for x, z, name in ((0, 4, "short_grass"), (1, 2, "poppy"), (2, 1, "short_grass"),
                       (4, 1, "short_grass"), (7, 1, "short_grass"), (8, 1, "dandelion"),
                       (9, 0, "short_grass")):
        sprite = FARM["vanilla_image"](view.jar, "block/" + name)
        if name == "short_grass":
            tinted = ImageOps.colorize(sprite.convert("L"), "#243717", "#a4cd53").convert("RGBA")
            tinted.putalpha(sprite.getchannel("A"))
            sprite = tinted
        for a, b in ((1, 15), (15, 1)):
            points = ((16*x + 1, 16, 16*z + a), (16*x + 15, 16, 16*z + b), (16*x + 1, 0, 16*z + a))
            stage.faces.append(FARM["Face"](points, sprite, 1))
    return render(stage, size, paper, 22, 26, ground)


def preview(jar, tiles, models):
    def gallery(images, blocks):
        return Preview(jar, {k: v.convert("RGBA") for k, v in images.items()}, blocks, BASE["blockstates"]())

    old = gallery(BASE["textures"](), BASE["block_models"]())
    new = gallery(tiles, models)
    paper, ink, quiet, rust, hair = "#f1eee4", "#27352f", "#636c60", "#a24b2b", "#c9c6b5"
    page = Image.new("RGB", (1760, 1536), paper)
    draw = ImageDraw.Draw(page)

    def label(x, y, text, pt=19, color=ink, bold=False, anchor="lm"):
        font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", pt)
        draw.text((x, y), text, color, font, anchor=anchor)

    draw.rectangle((46, 36, 55, 74), fill=rust)
    label(74, 54, "工事与陈设", 38, bold=True)
    label(310, 58, "REGIONMEMES    /    BEATJAP", 19, quiet, True)
    label(1712, 58, "16 × 16    ·    方块材质对照", 21, quiet, anchor="rm")
    draw.line((46, 104, 1714, 104), fill=ink, width=2)
    for i, (name, title, yaw, pitch, span) in enumerate((
        ("ammo_crate", "木制弹药箱", 30, 26, 26), ("cheval_de_frise", "木制拒马", 37, 21, 26),
        ("tunnel_hatch", "地道入口", 26, 44, 26), ("radio", "电子管收音机", 26, 21, 21),
    )):
        x, y = 46 + i % 2 * 854, 137 + i // 2 * 366
        label(x + 6, y, "0" + str(i + 1), 19, rust, True)
        label(x + 48, y, title, 24, bold=True)
        for j, view in enumerate((old, new)):
            stage = view.stage()
            view.place(stage, {"model": "beatjap:block/" + name, "y": 180 if i == 2 else 0}, (0, 0, 0))
            patch = render(stage, (378, 266), paper, yaw, pitch, span=span)
            left = x + 8 + j * 420
            page.paste(patch, (left, y + 24))
            label(left + 189, y + 310, "新版" if j else "旧版", 19, rust if j else quiet, bool(j), "mm")
        draw.line((x, y + 334, x + 810, y + 334), fill=hair)

    label(50, 911, "草地上的比例", 26, bold=True)
    label(1712, 912, "原版参照    木桶  ·  工作台  ·  箱子  ·  橡木栅栏  ·  玩家", 18, quiet, anchor="rm")
    page.paste(meadow(new, (1690, 561), paper), (35, 945))
    target = ROOT / "_preview/ab_forts.png"
    target.parent.mkdir(exist_ok=True)
    page.save(target)


def main():
    tiles, models = assets()
    for name, image in tiles.items():
        image.save(ASSETS / f"textures/block/{name}.png")
    for name, block in models.items():
        BASE["put_json"](ASSETS / f"models/block/{name}.json", block)
    with ZipFile(CLIENT) as jar:
        preview(jar, tiles, models)


if __name__ == "__main__":
    main()
