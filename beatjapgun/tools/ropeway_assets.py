"""Freight ropeway. Run python -I beatjapgun/tools/ropeway_assets.py from the worktree."""
import json
from math import radians
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFont


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
DETAIL = ROOT / "_preview/art-ropeway"
BLOCK = "beatjapgun:block/"
STATION, TOWER, BUCKET = "ropeway_station", "ropeway_tower", "ropeway_bucket"
ROPE = "steel_rope"
YAW = {"north": 0, "east": 90, "south": 180, "west": 270}
NAMES = {
    STATION: ("索道站", "Ropeway Station"),
    TOWER: ("中继塔", "Ropeway Relay Tower"),
    ROPE: ("钢丝绳", "Steel Wire Rope"),
}

# Cast iron, tinned wire, green enamel, timber and copper. One character per texel.
COLORS = {
    ".": "#19191e", "k": "#24272a", "d": "#373c3b", "i": "#59615d",
    "s": "#818881", "l": "#b2b7a9", "h": "#e4e5d3",
    "a": "#39414c", "b": "#626e7b", "c": "#92a1ab", "f": "#d5dedc",
    "p": "#203e38", "g": "#30594f", "j": "#427262", "m": "#60947b", "n": "#81ac8d",
    "u": "#4c3024", "w": "#72452c", "o": "#995f35", "t": "#bb8046", "y": "#dfa560",
    "r": "#743f27", "v": "#b36536", "q": "#e79a4b", "+": "#ffda83",
}
PALETTE = {k: ImageColor.getrgb(v) for k, v in COLORS.items()}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def paint(image, x, y, rows):
    for v, row in enumerate(rows.split()):
        for u, pixel in enumerate(row):
            if pixel != "_":
                image.putpixel((x+u, y+v), PALETTE[pixel])


def tile(name, *regions):
    image = Image.new("RGB", (16, 16), PALETTE["d"])
    for region in regions:
        paint(image, *region)
    image.save(ASSETS / f"textures/block/ropeway_{name}.png")


def textures():
    # Deck, steel shoes and two lengths of oak sill.
    tile("deck", (0, 0, """
        sdiiiiiiiiiiiids
        dlssssssssssssid
        istttytttttyttdi
        isoooottooowoodi
        iswwwwwwwwwwwwdi
        istooyttttotttdi
        isowoooottoooodi
        isoooowwooootodi
        iswwwwwwwwwwwwdi
        isttttotttytttdi
        isooootoooowoodi
        iswwwwwwwwwwwwdi
        istttyttttottydi
        isooooowoooootdi
        diidddddddddddid
        sdiiiiiiiiiiiids
    """))
    tile("frame", (0, 0, """
        lsiytttyttttyisl
        sldoowoootooodls
        dkkwwuwwwwwuukkd
        ssiittotttotiiss
        ididowoooowodidi
        dkkdwwwwwwwwdkkd
        lssssiissssiiiii
        siiiiiiiiiiiiidd
        iddddddddddddddk
        kkkkkkkkkkkkkkkk
        nmmmmmmjmmmmmjjg
        mjjjjjjjjggjjjjp
        jjjggjjjjjjjjggp
        gppppppppppppppk
        lsssssssiisssssi
        iddddddddddddddk
    """))
    # Side bearing and the ends of the tower arms.
    tile("case", (0, 0, """
        lsnnmmmmmmmnsi
        sijjgppgjjjgid
        ijjpkiikpjjgid
        ijpkshlikpggid
        igdi+qvridgpid
        igdiqvrridjpid
        sgpkdiidkpgpid
        iggpkkkkpggpid
        ddggppppgggpdk
        kkkkkkkkkkkkkk
        lssnnmmmjjmmsi
        sidjgjjggjjgsd
        idppppppppppid
    """))
    tile("winch", (0, 0, """
        iaaaaaaaaa
        lbcbbcbbci
        sfcfcfcfcs
        scbcbcbcbi
        ibcabcbcad
        dabcababak
        kkkkkkkkkk
    """), (0, 7, """
        lcbcbcbcbs
        sfcfcfcfci
        sbcbcbcbci
        icbcbcbcbd
        ibabababad
        dabababakk
        kkkkkkkkkk
    """), (10, 0, """
        lsilsd
        sgdisd
        mnpjgp
        jjggjp
        ggpjgp
        lsiisd
        s+dild
        ivdidk
        ggpggp
        idkddk
    """))
    # The dark opening sits two texels behind the bumper and the wooden roller.
    tile("hatch", (0, 0, """
        diiiiiiiid
        dk......kd
        dk......kd
        kk......kk
        dk......kd
        ik......ki
        dk......kd
        kkddddddkk
        idkkkkkkdi
        dddddddddd
    """), (0, 10, """
        lmjjnmmjms
        ijg+qq+gjd
        dppgqqgppk
        sytttyttys
        dowoootowd
        iwwuwwuwwi
    """), (10, 0, """
        lsslsi
        sidisd
        dlidis
        sildis
        siddis
        sididi
        iiddii
        diddid
        idkddk
        dkkdkk
    """))
    tile("saddle", (0, 0, """
        lssi++isss
        sjg+qq+gjd
        sj+qggq+jd
        sjqggggqjd
        ijjggggjjd
        smjjggjjjd
        sljjjjjjld
        iddddddddk
    """), (0, 8, """
        lsssiisssssi
        s+djmgjgid+d
        ivgjjggjjgvi
        dkkppppppkkk
        lssssiissssi
        smjjjgjjjjgi
        sjjjgggjjjgi
        iddddddddddd
    """), (12, 0, """
        +qqv
        qvvr
        lvvi
        iddk
        +yqv
        qvvr
        rrrr
        kkkk
    """))
    tile("tower", (0, 0, """
        tyywoylsiisl
        otowtoidkkid
        otowtoidkkid
        toowooidkkid
        otowtoidkkid
        otowooidkkid
        ootwooidkkid
        otowtoidkkid
        otowtoidkkid
        wwwuwwidkkid
        lssssilsiisl
        sidlidsidlid
        idddddiddddd
        dkkkkkdkkkkk
        lsissilsissi
        idkidkidkidk
    """), (12, 0, """
        lsi
        sld
        sid
        njg
        mjg
        mjg
        mjg
        mgp
        mjg
        njg
        mjg
        sid
        sld
        idk
    """))
    tile("bucket", (0, 0, """
        lssssssssi
        iytttyttys
        doootwoood
        dkwwwwwwkd
        lsissislis
        sttttyttti
        iowooowood
        dwwwwwwwwk
        wwooooooww
        woottoooow
        uwwwwwwwwu
        wooooowtow
        wotoooooww
        uwwwwwwwwu
        wooootooow
        wwooooooww
    """), (10, 0, """
        lslsls
        sisisi
        ididid
        l+lsll
        ivdiid
        sisisi
        sisisd
        idiidd
        lsisss
        siiidd
        idkdkd
        dkkdkk
    """))

    coil = Image.new("RGBA", (16, 16))
    paint(coil, 0, 0, """
        _____kkkkk______
        ___kkcffcbkk____
        __kcfbaabccbk___
        _kfbaaccbaabck__
        _kcaafkkkcbabk__
        krvqkk___kfrvrk_
        kq+qrk___krq+qk_
        kbvrak___kabvrk_
        kcbafk___kbacbk_
        _kfacckkkbacafk_
        _kbfaabcbacbcbk_
        __kbcbaaabaccak_
        ___kabbccbarqvk_
        ____kkkkkk_k+qk_
        ___________kcbk_
        ____________kk__
    """)
    coil.save(ASSETS / "textures/item/steel_rope.png")


def box(start, end, default, **sides):
    """Textures are (sprite, u, v) with a 1:1 crop unless width and height follow."""
    x, y, z = (b-a for a, b in zip(start, end))
    faces = {}
    for side, width, height in (("north", x, y), ("south", x, y), ("west", z, y),
                                ("east", z, y), ("up", x, z), ("down", x, z)):
        region = sides.get(side, default)
        if region is None:
            continue
        key, u, v, *size = region
        w, h = size or (width, height)
        faces[side] = {"texture": "#" + key, "uv": [u, v, u+w, v+h]}
    return {"from": start, "to": end, "faces": faces}


IRON = ("frame", 0, 6)
GREEN = ("frame", 0, 10)
BOARD = ("deck", 0, 0)


def guides():
    # Slot runs along Z. The two halves leave the eye free at (8, 15, 8).
    return [box([x, 14, 6], [x+2, 16, 10], ("saddle", 12, 0),
                up=("saddle", 13, 0), down=None) for x in (4, 10)]


def station():
    parts = [
        box([0, 0, 0], [16, 3, 16], ("frame", 0, 0), east=("frame", 0, 3),
            west=("frame", 0, 3), up=BOARD, down=BOARD),
        box([3, 5, 2], [13, 12, 9], ("winch", 0, 0), up=("winch", 0, 7),
            east=None, west=None, south=None),
        box([3, 3, 9], [13, 13, 13], ("hatch", 0, 0), up=GREEN,
            down=None, east=None, west=None),
        box([3, 10, 13], [13, 13, 15], IRON, south=("hatch", 0, 10),
            up=GREEN, north=None, east=None, west=None),
        box([3, 3, 13], [13, 5, 16], ("hatch", 0, 13), north=None, down=None),
        box([3, 13, 6], [13, 14, 14], IRON, up=("saddle", 0, 0),
            down=("deck", 3, 6)),
    ]
    for x in (0, 13):
        parts.append(box([x, 3, 1], [x+3, 13, 15], ("case", 0, 0),
                         north=("winch", 10, 0), south=("hatch", 10, 0),
                         up=("tower", 12, 0), down=None,
                         east=("case", 14, 0, -14, 10)))
    return parts + guides()


def tower():
    # Set the posts behind the saddle so the turn clears the open front.
    parts = [box([2, 0, 12], [14, 1, 15], ("frame", 2, 1), up=("frame", 2, 10),
                 down=("deck", 3, 6), east=None, west=None)]
    for x, arm, u, guide in ((0, 0, 0, 1), (14, 13, 6, 13)):
        parts.extend([
            box([x, 0, 12], [x+2, 2, 16], ("tower", 0, 10),
                up=("tower", 12, 0), down=("tower", 12, 0)),
            box([x, 2, 13], [x+2, 11, 16], ("tower", 0, 0),
                north=("tower", 4, 0), south=("tower", 4, 0), up=None, down=None),
            box([arm, 11, 9], [arm+3, 14, 16], ("case", 0, 10),
                north=("saddle", 6-u, 8), south=("saddle", u, 8),
                up=("tower", 6, 0), down=("deck", 0, 0)),
            box([guide, 14, 8], [guide+2, 16, 11], ("saddle", 12, 0),
                up=("saddle", 13, 0), down=IRON),
        ])
    return parts


def bucket():
    # Clear hold X=4..12, Z=5..11. A 6 px cube on the floor reaches Y=9.
    parts = [
        box([3, 2, 4], [13, 3, 12], ("bucket", 0, 3),
            up=("bucket", 0, 8), down=("bucket", 0, 8)),
        box([3, 10, 7], [13, 11, 9], IRON, up=IRON),
        box([7, 11, 7], [9, 13.5, 9], ("bucket", 10, 2), down=None, up=IRON),
        box([6.25, 13.5, 7.5], [9.75, 13.8125, 8.5], ("saddle", 12, 1, 3, 1),
            up=("saddle", 12, 2), down=IRON),
        box([6.25, 16.1875, 7.5], [9.75, 16.5, 8.5], ("saddle", 12, 0, 3, 1),
            up=("saddle", 12, 0), down=IRON),
    ]
    for x in (6.25, 9):
        parts.append(box([x, 13.8125, 7.5], [x+.75, 16.1875, 8.5], ("saddle", 13, 1),
                         up=None, down=None))
    for z in (4, 11):
        parts.append(box([3, 3, z], [13, 5, z+1], ("bucket", 0, 0), down=None))
    for x in (3, 12):
        parts.extend([
            box([x, 3, 5], [x+1, 5, 11], ("bucket", 1, 4), up=("tower", 12, 0),
                north=None, south=None, down=None),
            box([x, 5, 7], [x+1, 10, 9], ("bucket", 10, 0), up=None, down=None),
        ])
    return parts


def generate():
    textures()
    for name, parts, particle in ((STATION, station(), "case"), (TOWER, tower(), "tower"),
                                  (BUCKET, bucket(), "bucket")):
        keys = {face["texture"][1:] for part in parts for face in part["faces"].values()}
        sprites = {key: BLOCK + "ropeway_" + key for key in sorted(keys)}
        write(ASSETS / f"models/block/{name}.json", {
            "parent": "minecraft:block/block", "textures": {**sprites, "particle": "#" + particle},
            "elements": parts,
        })
    for name in (STATION, TOWER):
        variants = {}
        for direction, yaw in YAW.items():
            variant = {"model": BLOCK + name}
            if yaw:
                variant["y"] = yaw
            variants["facing=" + direction] = variant
        write(ASSETS / f"blockstates/{name}.json", {"variants": variants})
    write(ASSETS / "models/item/steel_rope.json", {
        "parent": "minecraft:item/generated", "textures": {"layer0": "beatjapgun:item/steel_rope"}
    })
    langs = {"zh_cn": {}, "en_us": {}}
    for name, (zh, en) in NAMES.items():
        kind = "item" if name == ROPE else "block"
        write(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjapgun:{kind}/{name}"}
        })
        key = f"{kind}.beatjapgun.{name}"
        langs["zh_cn"][key], langs["en_us"][key] = zh, en
    write(ROOT / "_lang_fragment.json", langs)


# Only the preview uses the shared orthographic renderer and the sample parcel.
RENDER = run_path(str(Path(__file__).with_name("preview_models.py")))
CORNERS = {**RENDER["FACE_CORNERS"], "up": (2, 3, 6), "down": (4, 5, 0)}
LIGHT = {"north": .94, "south": .94, "east": .78, "west": .78, "up": 1.06, "down": .6}


def load_model(name):
    data = json.loads((ASSETS / f"models/block/{name}.json").read_text(encoding="utf-8"))
    tiles = {key: Image.open(ASSETS / ("textures/" + value.split(":")[1] + ".png")).convert("RGBA")
             for key, value in data["textures"].items() if key != "particle"}
    return data["elements"], tiles


def loaded_bucket():
    parts, tiles = load_model(BUCKET)
    parcel = Image.new("RGBA", (6, 6))
    paint(parcel, 0, 0, """
        yhhhhh
        tlyyhl
        yhyylh
        ylytlh
        tlttls
        owttwo
    """)
    parts.append(box([5, 3, 5], [11, 9, 11], ("parcel", 0, 0)))
    tiles["parcel"] = parcel
    return parts, tiles


class View:
    def __init__(self, size, scale, yaw, pitch, origin=None):
        self.canvas = Image.new("RGBA", size)
        self.depth = [float("-inf")] * (size[0]*size[1])
        self.origin = origin or (size[0]/2, size[1]/2)
        self.scale = scale
        self.angles = radians(yaw), radians(pitch)

    def project(self, point):
        x, y, z = RENDER["project"](point, *self.angles)
        return self.origin[0] + x*self.scale, self.origin[1] + y*self.scale, z

    def add(self, model, center=(0, 0, 0), reverse=False):
        parts, tiles = model
        direction = -1 if reverse else 1
        cx, cy, cz = center
        for part in parts:
            vertices = [self.project((cx + direction*(x-8), cy+y-8, cz + direction*(z-8)))
                        for x, y, z in RENDER["corners"](part)]
            for side, face in part["faces"].items():
                points = [vertices[i] for i in CORNERS[side]]
                (x, y, _), (u, v, _), (s, t, _) = points
                if (u-x)*(t-y) <= (v-y)*(s-x):
                    continue
                u0, v0, u1, v1 = face["uv"]
                tile = tiles[face["texture"][1:]].crop((min(u0, u1), v0, max(u0, u1), v1))
                if u1 < u0:
                    tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                tile = ImageEnhance.Brightness(tile).enhance(LIGHT[side])
                RENDER["rasterize"](self.canvas, self.depth, points, tile)

    def cable(self, start, end):
        # An open-ended 1 px square section between actual 3-D attachment points.
        for a, b, color in [((.5, -.5), (.5, .5), "#343840"),
                            ((.5, .5), (-.5, .5), "#87909a")]:
            points = [self.project((x+dx, y+dy, z)) for (x, y, z), (dx, dy)
                      in ((start, a), (end, a), (start, b))]
            RENDER["rasterize"](self.canvas, self.depth, points, Image.new("RGBA", (1, 1), color))


def portrait(model, yaw, pitch, scale, size=320):
    view = View((size, size), scale, yaw, pitch)
    view.add(model)
    return view.canvas


def valley():
    """Pixel backdrop for the scale diagram only."""
    img = Image.new("RGB", (360, 120), "#c3dedc")
    d = ImageDraw.Draw(img)
    for x, y, w in ((8, 11, 41), (112, 21, 34), (184, 7, 25), (217, 9, 11), (265, 24, 36)):
        d.rectangle((x, y, x+w, y+2), "#edf0da")
        d.rectangle((x+w//4, y-2, x+w*3//4, y), "#edf0da")
    d.rectangle((0, 41, 359, 100), "#dee6d4")
    for color, heights in [
        ("#9fbbb6", [28, 32, 39, 45, 38, 43, 37, 32, 42, 47, 53, 46, 51, 47, 39, 41, 32, 36, 31]),
        ("#7f9e99", [45, 41, 43, 53, 52, 57, 52, 55, 62, 59, 57, 52, 53, 47, 45, 36, 42, 46, 48]),
        ("#577e75", [50, 51, 55, 63, 60, 67, 69, 70, 71, 68, 71, 67, 64, 60, 57, 52, 48, 55, 51]),
    ]:
        for i, (a, b) in enumerate(zip(heights, heights[1:])):
            for n in range(5):
                x, y = 20*i+4*n, round(a+(b-a)*n/5)
                d.rectangle((x, y, x+3, 90), color)
                if color == "#577e75":
                    h = (5, 2, 4, 7, 3, 1, 3)[(i*5+n) % 7]
                    d.rectangle((x+1, y-h, x+2, y), color)
                    d.rectangle((x, y-h//2, x+3, y), color)
    d.rectangle((0, 81, 359, 119), "#578c93")
    d.rectangle((0, 81, 359, 83), "#436e70")
    d.rectangle((0, 94, 359, 119), "#4f8189")
    for k in range(62):
        x, y = (13+k*67) % 360, 84+(k*17) % 36
        d.line((x, y, x+3+k%11, y), ("#81aead", "#3c717b", "#669799")[k % 3])
    for y, width in ((108, 15), (111, 24), (114, 11), (117, 14)):
        d.line((180-width, y, 180+width, y), "#37636a", 2)
    return img.resize((1440, 480), Image.Resampling.NEAREST)


def river_scene():
    scene = View((1440, 480), 5.75, -12, 12, (720, 214))
    # Each bank is one block higher. The pier is scenery, outside the tower model.
    deck = Image.open(ASSETS / "textures/block/ropeway_deck.png").convert("RGBA")
    grass = Image.new("RGBA", (16, 16), "#829657")
    stone = Image.new("RGBA", (16, 16), "#757975")
    log = Image.new("RGBA", (16, 16), "#795335")
    for x, y, w, h in ((0, 0, 5, 3), (7, 0, 4, 2), (4, 4, 5, 2), (11, 3, 5, 4),
                       (1, 8, 4, 2), (6, 7, 6, 5), (0, 13, 4, 3), (10, 13, 5, 3)):
        region = (x, y, x+w-1, y+h-1)
        ImageDraw.Draw(stone).rectangle(region, "#89897d" if y%2 else "#636869")
        ImageDraw.Draw(grass).rectangle(region, "#9ca961" if y%2 else "#788650")
        ImageDraw.Draw(log).rectangle((x, y, x+1, y+2*h), "#906341" if y%2 else "#583d2b")
    bank = stone.copy()
    bank.paste(grass.crop((0, 0, 16, 4)))
    for x in (1, 2, 7, 10, 11, 12):
        ImageDraw.Draw(bank).line((x, 4, x, 5+x%2), "#63784a")
    tiles = {"bank": bank, "grass": grass, "stone": stone, "log": log, "deck": deck}
    rock = ("stone", 0, 0)
    cliff = box([0, 0, 0], [16, 16, 16], rock)
    turf = box([0, 0, 0], [16, 16, 16], ("bank", 0, 0), up=("grass", 0, 0))
    for side in (-1, 1):
        for x in range(-32, 48, 16):
            for z in (96, 112, 128, 144):
                height = -side*16 - 16 - (16 if x > 0 and z == 96 else 0)
                scene.add(([turf], tiles), (x, height, z*side))
                for y in range(height-16, -80, -16):
                    scene.add(([cliff], tiles), (x, y, z*side))
    pier = [box([0, 5, 0], [16, 8, 16], ("log", 0, 0), up=BOARD)]
    for x in (1, 11):
        for z in (2, 10):
            pier.append(box([x, -23, z], [x+4, 5, z+4], ("log", 0, 0, 4, 16)))
    scene.add((pier, tiles), (0, -8, 0))
    station_model = load_model(STATION)
    scene.add(station_model, (0, -16, 96))
    scene.add(load_model(TOWER))
    scene.add(station_model, (0, 16, -96), reverse=True)
    scene.cable((0, -9, 96), (0, 7, 0))
    scene.cable((0, 7, 0), (0, 23, -96))
    for z in (48, -48):
        scene.add(loaded_bucket(), (0, -z/6, z))
    image = valley()
    image.paste(scene.canvas, mask=scene.canvas)
    return image


def preview():
    DETAIL.mkdir(parents=True, exist_ok=True)
    ink, muted, paper, copper = "#193831", "#476159", "#f4f1e5", "#f5b15b"
    sheet = Image.new("RGB", (1536, 1432), paper)
    pen = ImageDraw.Draw(sheet)

    def label(x, y, text, size=20, color=ink, bold=False, anchor="lm"):
        face = "msyhbd.ttc" if bold else "msyh.ttc"
        font = ImageFont.truetype(face, size)
        pen.text((x, y), text, font=font, fill=color, anchor=anchor)

    pen.rectangle((0, 0, 1535, 105), ink)
    pen.rectangle((48, 29, 56, 76), copper)
    label(78, 50, "货运索道", 42, paper, True)
    label(302, 56, "二期   /   方块与物品", 22, "#b7cfbf")
    label(1488, 38, "R28    REGION MEMES", 22, copper, True, "rm")
    label(1488, 72, "离线模型合成预览  ·  非实机截图", 19, paper, anchor="rm")

    station_model, tower_model = load_model(STATION), load_model(TOWER)
    gallery = [
        ("station-front", station_model, 62, 24, "索道站  ·  正面", "接索面   /   钢丝卷筒"),
        ("station-back", station_model, -66, 19, "索道站  ·  背面", "交货口   /   木滚筒"),
        ("tower", tower_model, 61, 23, "中继塔", "双柱之间预留过斗空间"),
        ("bucket", load_model(BUCKET), 59, 16, "吊斗", "空斗   /   仅供动态渲染"),
    ]
    for i, (file, model, yaw, pitch, title, caption) in enumerate(gallery):
        x = 48 + 364*i
        pen.rectangle((x, 130, x+347, 445), "#dedfd2")
        art = portrait(model, yaw, pitch, 12.8)
        art.save(DETAIL / (file + ".png"))
        sheet.paste(art, (x+14, 121), art)
        label(x+174, 475, title, 24, ink, True, "mm")
        label(x+174, 509, caption, 18, muted, anchor="mm")
    portrait(loaded_bucket(), 67, 12, 17).save(DETAIL / "bucket-loaded.png")

    pen.rectangle((48, 548, 664, 826), "#e3e4d9")
    label(72, 582, "物品栏", 25, bold=True)
    label(636, 582, "原尺寸 1×   /   像素放大 6×", 18, muted, anchor="rm")
    sprites = [portrait(model, 45, 30, .625, 16) for model in (station_model, tower_model)]
    sprites.append(Image.open(ASSETS / "textures/item/steel_rope.png").convert("RGBA"))
    inventory = Image.new("RGBA", (54, 18), "#8b8b8b")
    for i, (name, icon) in enumerate(zip(NAMES, sprites)):
        x = 78 + i*194
        slot = Image.new("RGB", (18, 18), "#8b8b8b")
        border = ImageDraw.Draw(slot)
        border.line((0, 17, 0, 0, 17, 0), "#393939")
        border.line((1, 17, 17, 17, 17, 1), "#ffffff")
        slot.paste(icon, (1, 1), icon)
        inventory.paste(slot, (18*i, 0))
        sheet.paste(slot, (x, 665))
        sheet.paste(slot.resize((108, 108), Image.Resampling.NEAREST), (x+34, 620))
        label(x+88, 767, NAMES[name][0], 21, anchor="mm")
    inventory.save(DETAIL / "inventory-1x.png")
    inventory.resize((324, 108), Image.Resampling.NEAREST).save(DETAIL / "inventory-6x.png")

    pen.rectangle((688, 548, 1487, 826), "#d6e1d8")
    head = View((440, 278), 11.8, 32, 14, (220, 140))
    head.add(tower_model, (0, 0, 11))
    head.add(loaded_bucket(), (0, 0, -11))
    head.cable((0, 7, 24), (0, 7, -24))
    head.canvas.save(DETAIL / "tower-head.png")
    sheet.paste(head.canvas, (688, 548), head.canvas)
    label(1152, 594, "绳槽与吊耳", 25, bold=True)
    label(1152, 638, "统一挂点    (8, 15, 8) / 16", 20, muted)
    label(1152, 675, "货物中心    (8, 6, 8) / 16", 20, muted)
    label(1152, 712, "满格模型等比缩放至 0.375", 20, muted)
    label(1152, 773, "示例包裹仅用于预览", 18, muted)
    label(48, 869, "跨河挂索示意", 26, bold=True)
    label(1488, 870, "两岸高差 2 格    /    每段水平跨度 6 格    /    木架由玩家搭建", 19, muted, anchor="rm")
    river = river_scene()
    river.save(DETAIL / "river.png")
    sheet.paste(river, (48, 906))
    sheet.save(DETAIL.with_suffix(".png"))
    (DETAIL / "README.md").write_text("""# 货运索道 · R28 离线合成预览

在工作树根目录运行 `python -I beatjapgun/tools/ropeway_assets.py`。使用 Pillow、仓库内的
preview_models.py 和本机微软雅黑。主图为 ../art-ropeway.png，物品栏光照为近似值。

- 以方块西北下角为原点，X 向东，Y 向上，Z 向南。以下坐标均按 16 单位一格。
- 站和塔默认朝北，东、南、西分别绕 Y 转 90°、180°、270°。站北面接索，南面交货。
- 站、塔绳槽和吊耳共用 (8, 15, 8)。绳槽沿 Z 轴，吊耳净孔为 X 7..9、Y 13.8125..16.1875。
  将 beatjapgun:block/ropeway_bucket 的吊耳中心对准索上插值点，斗身竖直，绕 Y 随线路转向。
- 斗内净空 X 4..12、Z 5..11，底板上表面 Y=3。货物中心 (8, 6, 8)，相对吊耳向下 9/16 格。
  建议单位方块等比缩放 0.375，成品边长 6/16 格。物品自带变换时按实际包围盒居中并缩放。
- 塔柱靠后，折线朝开口一侧转弯。斗身在吊耳下缘 Y=13.5 处收起，货物跟随斗底。
- 吊斗无物品定义。合成图中的场景仅用于说明比例，钢索和吊斗由客户端动态绘制。
""", encoding="utf-8")


if __name__ == "__main__":
    generate()
    preview()
    print("Generated ropeway assets, _lang_fragment.json and _preview/art-ropeway.png")
