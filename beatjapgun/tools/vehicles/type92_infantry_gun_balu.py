"""Captured Type 92 with cloth draped over the shield and tied around the barrel."""

from pathlib import Path
from runpy import run_path

BASE = run_path(str(Path(__file__).with_name("type92_infantry_gun.py")))
SPEC = {
    **BASE["SPEC"],
    "zh_cn": "九二式步兵炮（八路军缴获）",
    "en_us": "Type 92 Battalion Gun (Captured)",
    "preview_subtitle": "EIGHTH ROUTE ARMY / FIELD CAMOUFLAGE",
    "seed": 920071,
}

# Adjacent rectangles form a few connected chips along the plate edges.
SHIELD_CHIPS = (
    (-4.90, -4.12, 8.20, 8.68), (-4.90, -4.43, 8.68, 9.04),
    (2.53, 3.75, 5.56, 5.96), (2.89, 3.57, 5.96, 6.28),
    (-2.56, -1.84, 13.96, 14.33),
)
UNDERCOAT = (78, 77, 62)


def build(g):
    BASE["build"](g)
    g.box("shield", "cloth_over_edge", (1.40, 14.23, -9.61), (4.60, 14.53, -8.69), "indigo")
    g.box("shield", "cloth_front", (1.40, 11.63, -9.60), (4.60, 14.49, -9.25), "indigo")
    g.box("shield", "cloth_back", (1.40, 12.99, -8.97), (4.60, 14.49, -8.70), "indigo")
    g.box("shield", "cloth_fold", (3.81, 11.35, -9.71), (4.60, 14.47, -9.55), "indigo")

    wrap = (0, BASE["TRUNNION"][1], -11.77)
    octagon = BASE["octagon"]
    octagon(g, "barrel", "cloth_wrap", wrap, .99, 1.48, "barrel_cloth", "z")
    # Three crossed strips make a shallow six-sided tie around the cloth.
    for index, angle in enumerate((0, 60, 120)):
        half_depth = .10 - index * .005
        g.box("barrel", f"hemp_tie_{index + 1}",
              (-.60, wrap[1] - 1.04, wrap[2] - half_depth),
              (.60, wrap[1] + 1.04, wrap[2] + half_depth), "hemp",
              axis="z", angle=angle, pivot=wrap)
    g.box("barrel", "hemp_knot", (.34, 10.61, -11.96), (.65, 10.91, -11.55),
          "hemp", axis="y", angle=18)


def paint_cloth(sample):
    cube, face = sample.cube, sample.face
    x, _, z = sample.point
    shade = {"up": 7, "down": -9}.get(face, 0)
    if cube.material == "hemp":
        color = (162, 130, 83)
        shade += 8 * (sample.u > .67)
    elif cube.material == "barrel_cloth":
        color = (88, 104, 111)
        shade += 10 * (z < -12.22) - 8 * (z > -11.29)
    else:
        color = (90, 105, 111)
        # Broad vertical folds and a dark sewn hem on the hanging faces.
        shade += 11 * (1.85 < x < 2.38) - 12 * (3.22 < x < 3.81)
        shade += 7 * (cube.name == "cloth_fold")
        if face in ("north", "south") and cube.name != "cloth_over_edge":
            shade -= 13 * (sample.v > .89)
    return tuple(channel + shade for channel in color)


def paint(sample, rng):
    cube, face, (x, y, z) = sample.cube, sample.face, sample.point
    if cube.material in ("indigo", "barrel_cloth", "hemp"):
        return paint_cloth(sample)

    material = cube.material
    color = BASE["PALETTE"][material]
    shade = {"up": 8, "down": -12}.get(face, 0)
    u, v = sample.u, sample.v
    edge = min(u, v, 1 - u, 1 - v)

    if material == "shield" and face in ("north", "south"):
        border = abs(x) > 4.70 or y < 5.76 or y > 14.13
        shade += 8 * border
        if x > 3.15 - .37 * (y - 6):
            color = (113, 119, 75)
        if any(x0 <= x < x1 and y0 <= y < y1 for x0, x1, y0, y1 in SHIELD_CHIPS):
            color, shade = UNDERCOAT, 0
        if any(abs(abs(x) - 4.25) < .22 and abs(y - height) < .22 for height in (6.43, 12.65)):
            color, shade = BASE["PALETTE"]["fittings"], 0
    elif material == "muzzle" and face == "north":
        r2 = x * x + (y - BASE["TRUNNION"][1]) ** 2
        if r2 < .56 ** 2:
            color = (35, 34, 29)
        elif r2 < .83 ** 2:
            color = (165, 157, 122)
    elif material == "rim":
        if face == "up":
            color = (89, 91, 78)
            shade += 11 * (u < .23 or u > .77)
        elif face in ("east", "west") and v < .31:
            color = (82, 84, 72)
    elif material == "wood":
        radial = (y - BASE["AXLE_Y"]) ** 2 + (z - BASE["AXLE_Z"]) ** 2
        shade += 7 * (radial > 17) - 6 * (radial < 2)
    elif material in ("trail", "painted", "tube", "slide"):
        shade += 5 * (edge < .07)
        if material == "trail" and face in ("east", "west"):
            shade -= 9 * (v > .75)
            if cube.name.endswith("_trail") and 11.35 <= z < 12.8 and v < .48:
                color = UNDERCOAT
    return tuple(channel + shade for channel in color)
