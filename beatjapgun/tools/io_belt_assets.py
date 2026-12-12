"""Generate the three automation blocks. Run python -I beatjapgun/tools/io_belt_assets.py."""
import json
from math import atan2, hypot, pi
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
BLOCK = "beatjapgun:block/"
BELT, LOADER, SORT = "conveyor_belt", "belt_loader", "sorting_belt"
NAMES = {
    BELT: ("输送带", "Conveyor Belt"),
    LOADER: ("装卸口", "Belt Loader"),
    SORT: ("分拣带", "Sorting Belt"),
}
YAW = {"north": 0, "east": 90, "south": 180, "west": 270}
TICKS = {"stopped": None, "normal": 2, "fast": 1}

# Cast iron, enamel and brass match industrial_ui.py. Leather stays warmer than iron.
INK, RIM, IRON, STEEL, EDGE, GLINT = (
    "#202225", "#373c3b", "#59615d", "#818881", "#b2b7a9", "#e4e5d3")
UMBER, OAK, GRAIN, HONEY = "#583722", "#91552d", "#bc7b3d", "#e5a65c"
BRONZE, BRASS, GOLD = "#82552d", "#d9a351", "#ffda83"
PINE, JADE, MINT = "#203e38", "#427262", "#81ac8d"
BLACK, SEAM, HIDE, WORN, TAN = "#1a191c", "#2d2728", "#423737", "#564743", "#795d49"


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def texture(name, tile):
    tile.save(ASSETS / f"textures/block/{name}.png")


def panel(draw, x, y, w, h, fill, high, low):
    right, bottom = x + w - 1, y + h - 1
    draw.rectangle((x, y, right, bottom), fill)
    draw.line([(x, bottom - 1), (x, y), (right - 1, y)], high)
    draw.line([(x + 1, bottom), (right, bottom), (right, y + 1)], low)


def sample(draw, x, y):
    # Empty brass-edged recess. Leave its centre available for the sample renderer.
    panel(draw, x, y, 6, 6, INK, GOLD, BRONZE)
    draw.rectangle((x+1, y+1, x+4, y+4), PINE)
    draw.line([(x+1, y+4), (x+4, y+4), (x+4, y+1)], JADE)


def stamp(draw, x, y, rows):
    colours = {"#": BRASS, "+": GOLD, "o": EDGE, ".": INK}
    for j, row in enumerate(rows):
        for i, char in enumerate(row):
            if char != " ":
                draw.point((x+i, y+j), colours[char])


CHEVRON = ("   ++   ", "  +##+  ", " +#..#+ ", "+#.  .#+", ".      .")
ARROW = ("  ++  ", " +##+ ", "+####+", "..##..", "  ##  ", "  ..  ")


def deck(frame, kind):
    # A left turn arrives from the west and exits north. Phase is measured
    # towards the inlet, so increasing the phase moves the leather northwards.
    bend = kind == "bend"
    tile = Image.new("RGB", (16, 16), INK)
    d = ImageDraw.Draw(tile)
    for z in range(16):
        for x in range(16):
            r = hypot(x+.5, z+.5) if bend else x+.5
            if r < 2 or r >= 14:
                d.point((x, z), IRON if r < 15 else RIM)
                continue
            travel = round(15 * atan2(z, x) / (pi/2)) if bend else z
            phase = (int(travel) + frame) % 4
            lane = int(r)
            colour = (SEAM, WORN, HIDE, HIDE)[phase]
            if lane in (2, 13):
                colour = BLACK
            elif lane in (3, 12):
                colour = TAN if phase == 2 else SEAM
            elif (phase, lane) in ((1, 5), (1, 6), (1, 10), (1, 9)):
                colour = TAN
            d.point((x, z), colour)
    if bend:
        for radius, c in ((12, INK), (13, STEEL), (14, IRON), (15, RIM)):
            d.arc((-radius, -radius, radius, radius), 0, 90, c)
        d.line([(0, 15), (3, 15)], STEEL)
        d.line([(15, 0), (15, 3)], STEEL)
        for x, y in ((0, 0), (10, 10), (14, 1), (1, 14)):
            panel(d, x, y, 2, 2, IRON, EDGE, INK)
        d.line((5, 15, 15, 15), RIM)
        d.line((15, 5, 15, 14), IRON)
        panel(d, 12, 12, 3, 3, BRASS, STEEL, INK)
        stamp(d, 2, 2, ("     ++   ", "    +##+  ", "   +####+ ", "   ..##.. ",
                        "    +##.  ", "++++##.   ", "####..    ", "....      "))
    elif kind == "split":
        for start in (0, 12):
            for x in (0, 14):
                panel(d, x, start, 2, 4, STEEL, EDGE, RIM)
        for x in (0, 1, 2, 3, 12, 13, 14, 15):
            d.line((x, 4, x, 11), WORN if x in (0, 15) else SEAM)
        stamp(d, 5, 1, ("  oo  ", " oooo ", "oooooo", "..oo..", "  oo  ", "  ..  "))
        stamp(d, 0, 5, ("   +      ", "  +#      ", " +#####+  ", "+#######+ ",
                        " .+#..+##.", "  .#  .##.", "   .   ##.", "       .. "))
        panel(d, 11, 5, 5, 6, JADE, MINT, PINE)
        d.rectangle((12, 6, 14, 9), INK)
        d.point((12, 6), BRASS)
    else:
        for x in (0, 14):
            panel(d, x, 0, 2, 16, IRON, STEEL, RIM)
            for z in (1, 13):
                panel(d, x, z, 2, 2, RIM, EDGE, INK)
            d.line((x, 5, x, 8), EDGE)
        stamp(d, 4, 5, CHEVRON)
    return tile


def hardware():
    # Top six rows of the side sprite are a continuous 16 x 6 channel.
    tile = Image.new("RGB", (16, 16), RIM)
    d = ImageDraw.Draw(tile)
    panel(d, 0, 0, 16, 6, IRON, EDGE, INK)
    d.line((0, 1, 15, 1), STEEL)
    d.line((4, 2, 11, 2), INK)
    d.line((4, 3, 11, 3), RIM)
    d.line((4, 4, 11, 4), STEEL)
    for x in (1, 12):
        d.rectangle((x-1, 1, x+3, 5), RIM)
        panel(d, x, 2, 3, 3, BRASS, STEEL, INK)
        d.point((x+1, 3), GOLD)
    # End lip and end grain of the channel.
    d.rectangle((0, 6, 15, 7), SEAM)
    d.line((2, 6, 13, 6), WORN)
    for x in (0, 14):
        panel(d, x, 6, 2, 6, IRON, STEEL, INK)
        d.point((x, 7), EDGE)
    panel(d, 3, 9, 10, 6, JADE, MINT, PINE)
    sample(d, 5, 9)
    texture(BELT + "_frame", tile)

    tile = Image.new("RGB", (16, 16), SEAM)
    d = ImageDraw.Draw(tile)
    for y in range(0, 16, 4):
        for j, c in enumerate((OAK, HONEY, GRAIN, UMBER)):
            d.line((0, y+j, 15, y+j), c)
        d.line((2, y+1, 4, y+1), GRAIN)
        d.line((9, y+2, 12, y+2), OAK)
        d.point((6, y+2), HONEY)
    for x in (0, 14):
        d.rectangle((x, 0, x+1, 15), RIM)
        for y in range(0, 16, 4):
            d.point((x, y+1), STEEL)
    texture(BELT + "_roller", tile)

    tile = Image.new("RGB", (16, 16), SEAM)
    d = ImageDraw.Draw(tile)
    for y in (0, 8):
        panel(d, 0, y, 16, 8, RIM, IRON, INK)
        d.rectangle((3, y+2, 12, y+5), INK)
        d.line((4, y+3, 10, y+3), SEAM)
    texture(BELT + "_base", tile)

def loader_tiles():
    for side in ("shell", "top", "inlet", "outlet", "throat"):
        tile = Image.new("RGB", (16, 16), INK)
        d = ImageDraw.Draw(tile)
        panel(d, 0, 0, 16, 16, IRON, EDGE, RIM)
        panel(d, 1, 1, 14, 14, IRON, STEEL, INK)
        panel(d, 2, 2, 12, 12, JADE, PINE, STEEL)
        if side in ("shell", "top"):
            for x in (1, 12):
                panel(d, x, 0, 3, 16, IRON, EDGE, RIM)
                for y in (2, 12):
                    panel(d, x, y, 2, 2, RIM, EDGE, INK)
            d.line((4, 3, 11, 3), MINT)
            stamp(d, 5, 5, ARROW)
            if side == "shell":
                tile = tile.transpose(Image.Transpose.ROTATE_90)
            else:
                for x in (5, 8):
                    d.line((x, 12, x+1, 12), PINE)
        elif side == "inlet":
            panel(d, 2, 2, 12, 12, BLACK, INK, EDGE)
            for y in (3, 10):
                d.rectangle((3, y, 12, y+2), OAK)
                d.line((3, y, 12, y), HONEY)
                d.line((6, y+1, 11, y+1), GRAIN)
                d.line((4, y+2, 8, y+2), UMBER)
            for x in (1, 13):
                panel(d, x, 5, 2, 6, RIM, STEEL, INK)
                d.point((x, 7), BRASS)
        elif side == "outlet":
            # Mitered iron lip around a real recess, with brass corner pins.
            panel(d, 1, 3, 14, 10, IRON, EDGE, INK)
            panel(d, 2, 4, 12, 8, RIM, STEEL, EDGE)
            d.rectangle((3, 5, 12, 10), BLACK)
            for x in (2, 13):
                for y in (4, 11):
                    d.point((x, y), BRASS)
            d.line((1, 14, 14, 14), EDGE)
            d.line((1, 15, 14, 15), STEEL)
            sample(d, 5, 0)
        else:
            d.rectangle((1, 1, 14, 14), RIM)
            panel(d, 3, 5, 10, 6, BLACK, INK, STEEL)
            d.line((4, 9, 11, 9), UMBER)
        texture(LOADER + "_" + side, tile)


# Explicit UV rectangles use the face-local top left as origin.
FULL = [0, 0, 16, 16]
FRAME = ("frame", [0, 0, 16, 6])
WOOD = ("roller", [2, 0, 14, 4])
SLOPE = {"origin": [8, 16, 8], "axis": "x", "angle": 45, "rescale": True}


def box(lo, hi, default=None, slope=False, **surfaces):
    element = {"from": lo, "to": hi, "faces": {}}
    if slope:
        element["rotation"] = SLOPE
    for side in (*YAW, "up", "down"):
        face = surfaces.get(side, default)
        if face:
            key, uv = (face, FULL) if isinstance(face, str) else face
            element["faces"][side] = {"texture": "#" + key, "uv": uv}
    return element


def drum(z):
    cap = ("frame", [0, 2, 4, 6])
    return box([2, 2, z], [14, 6, z+4], WOOD, up=None, east=cap, west=cap)


def foot(z):
    return box([.25, 0, z], [15.75, 2, z+4], ("base", [0, 0, 16, 2]),
               west=("frame", [4, 4, 8, 6]), east=("frame", [4, 4, 8, 6]))


def flat(kind):
    # The square deck has a single top face, including the two narrow rail caps.
    faces = {s: ("frame", [0, 6, 16, 8]) for s in YAW}
    if kind == "straight":
        walls = ["west", "east"]
        under = [drum(.5), drum(11.5)]
    elif kind in ("left", "right"):
        left = kind == "left"
        walls = ["east" if left else "west", "south"]
        x = 0 if left else 14
        start = .25 if left else 11.75
        under = [drum(.25),
                 box([start, 2, 4.25], [start+4, 6, 14], WOOD, up=None),
                 box([x, 2, 0], [x+2, 6, 4.25], ("frame", [0, 8, 2, 12]), up=None)]
    else:
        walls = []
        under = [drum(.25), drum(11.75)]
        for x in (0, 14):
            for z in (0, 12):
                under.append(box([x, 2, z], [x+2, 6, z+4], ("frame", [0, 8, 2, 12]),
                                 up=None, west=("frame", [0, 2, 4, 6]),
                                 east=("frame", [12, 2, 16, 6])))
        x = 13 if kind == "split_left" else 0
        side = "east" if x else "west"
        # The sample plate sits below the belt and faces away from the selected exit.
        under.append(box([x, 0, 4], [x+3, 6, 12], ("frame", [0, 6, 2, 12]),
                         up=None, **{side: ("frame", [4, 9, 12, 15])}))
    span = ("frame", [0, 2, 16, 6])
    for side in walls:
        faces[side] = ("frame", [0, 0, 16, 2])
        if side == "south":
            x = 0 if kind == "left" else 2
            lo, hi = [x, 2, 14], [x+14, 6, 16]
            under.append(box(lo, hi, ("frame", [0, 8, 2, 12]), up=None, south=span, north=span))
        else:
            x = 0 if side == "west" else 14
            under.append(box([x, 2, 0], [x+2, 6, 16], ("frame", [0, 8, 2, 12]),
                             up=None, west=span, east=span))
    return [box([0, 6, 0], [16, 8, 16], up="top", down="base", **faces),
            *under, foot(0), foot(12)]


def crest_plate(x, side):
    # After rescaling the edges run (side,-1,0) and (-side,-1,1).
    # Fold the plate inward to meet both Z=0 and Y+Z=24 under the deck.
    lo, hi = sorted((x, x+2*side))
    plate = box([lo, 23, 0], [hi, 24, 0], north=("frame", [5, 0, 7, 1]))
    plate["rotation"] = {"origin": [x, 24, 0], "x": -35.26439, "z": -45*side, "rescale": True}
    return plate


def ramp():
    # Rescaled 45°: y' = y + 8 - z, z' = z + y - 16. Trim the underside
    # near the crest to keep every vertex inside the block footprint.
    lip = ("frame", [0, 6, 16, 8])
    return [
        box([0, 16, 0], [16, 16, 16], slope=True, up="top", down="base"),
        box([0, 13, 3], [16, 16, 16], slope=True, west=FRAME, east=FRAME,
            north=lip, south=lip, down="base"),
        box([0, 15, 1], [16, 16, 3], slope=True, west=("frame", [0, 0, 2, 2]),
            east=("frame", [0, 0, 2, 2]), north=lip, down="base"),
        crest_plate(1, 1), crest_plate(15, -1),
        foot(12),
        box([.25, 2, 12], [15.75, 8, 16], ("frame", [0, 0, 4, 6]),
            north=("roller", [0, 0, 16, 4]),
            south=("roller", [0, 0, 16, 4]), up="base", down="base"),
        box([.25, 18, 0], [15.75, 22, 2], ("frame", [0, 0, 4, 6]),
            north=("roller", [0, 0, 16, 4]),
            south=("roller", [0, 0, 16, 4]), up="base", down="base"),
    ]


def loader():
    parts = [
        box([0, 0, 6], [16, 16, 16], ("shell", [3, 0, 13, 16]), east=("shell", [13, 0, 3, 16]),
            north="throat", south="inlet", up=("top", [0, 0, 16, 16]), down="base"),
        box([2, 4, 2], [14, 12, 6], ("throat", [0, 0, 16, 4]),
            north=("throat", [2, 4, 14, 12]), south=None),
        box([1, 3, 0], [15, 5, 3], ("outlet", [1, 11, 15, 13]),
            west=("outlet", [1, 3, 4, 5]), east=("outlet", [1, 3, 4, 5])),
        box([1, 11, .25], [15, 13, 3], ("outlet", [1, 14, 15, 16]),
            west=("outlet", [1, 3, 4, 5]), east=("outlet", [1, 3, 4, 5])),
        box([5, 10, 0], [11, 16, 2], ("frame", [0, 6, 2, 12]),
            north=("outlet", [5, 0, 11, 6]), up=("frame", [0, 0, 6, 2])),
    ]
    for x in (1, 13):
        parts.append(box([x, 5, 0], [x+2, 11, 3], ("outlet", [1, 5, 4, 11]),
                         north=("outlet", [x, 5, x+2, 11]), up=None, down=None))
    return parts

def model(name, textures, elements=None, parent="minecraft:block/block"):
    data = {"parent": parent, "textures": {k: BLOCK + v for k, v in textures.items()}}
    if elements is not None:
        data["textures"]["particle"] = "#frame"
        data["elements"] = elements
    write(ASSETS / f"models/block/{name}.json", data)


def register_assets(name, variants, item):
    write(ASSETS / f"blockstates/{name}.json", {"variants": variants})
    write(ASSETS / f"items/{name}.json",
          {"model": {"type": "minecraft:model", "model": BLOCK + item}})


def strip(name, frames):
    texture(name, frames[0])
    sheet = Image.new("RGB", (16, 64))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (0, 16*i))
    for speed in ("normal", "fast"):
        sprite = f"{name}_{speed}"
        texture(sprite, sheet)
        write(ASSETS / f"textures/block/{sprite}.png.mcmeta", {
            "animation": {"frametime": TICKS[speed], "interpolate": False, "frames": [0, 1, 2, 3]}
        })


def belts(name, prop, choices):
    states = {}
    for choice in choices:
        stem = f"{name}_{choice}"
        kind = choice if name == BELT else "split_" + choice
        surface = BELT + "_straight" if choice == "up" else stem
        if choice != "up":
            layout = "split" if name == SORT else "straight" if choice == "straight" else "bend"
            frames = [deck(i, layout) for i in range(4)]
            if choice == "right":
                frames = [ImageOps.mirror(im) for im in frames]
            strip(surface, frames)
        for speed in TICKS:
            suffix = "" if speed == "stopped" else "_" + speed
            if suffix:
                model(stem + suffix, {"top": surface + suffix}, parent=BLOCK + stem)
            else:
                model(stem, {"top": surface, "base": BELT + "_base", "frame": BELT + "_frame",
                             "roller": BELT + "_roller"}, ramp() if choice == "up" else flat(kind))
            for facing, yaw in YAW.items():
                variant = {"model": BLOCK + stem + suffix}
                if yaw:
                    variant["y"] = yaw
                states[f"facing={facing},{prop}={choice},speed={speed}"] = variant
    register_assets(name, states, name + "_" + choices[0])


def main():
    hardware()
    loader_tiles()
    belts(BELT, "shape", ("straight", "left", "right", "up"))
    belts(SORT, "turn", ("left", "right"))
    model(LOADER, {**{s: LOADER + "_" + s for s in ("shell", "top", "inlet", "outlet", "throat")},
                   "base": BELT + "_base", "frame": BELT + "_frame"}, loader())
    variants = {}
    for facing, angle in {**YAW, "up": 270, "down": 90}.items():
        variant = {"model": BLOCK + LOADER}
        if angle:
            variant["x" if facing in ("up", "down") else "y"] = angle
        variants[f"facing={facing}"] = variant
    register_assets(LOADER, variants, LOADER)
    write(ROOT / "_lang_fragment.json", {
        lang: {f"block.beatjapgun.{name}": pair[i] for name, pair in NAMES.items()}
        for i, lang in enumerate(("zh_cn", "en_us"))
    })
    print("Generated conveyor_belt, belt_loader, sorting_belt and _lang_fragment.json")


if __name__ == "__main__":
    main()
