"""Imported 3.7 cm PaK 36 with motor-tow wheels and the shield deployed."""

from math import atan2, cos, hypot, pi, radians, sin, tan


SPEC = {
    "zh_cn": "三七战防炮",
    "en_us": "3.7 cm PaK 36",
    "preview_subtitle": "RAKED SHIELD / NATIONAL REVOLUTIONARY ARMY",
    "texture_size": 256,
    "texels_per_unit": 1.85,
    "seed": 360037,
}

AXLE_Y = 6.35
AXLE_Z = .45
WHEEL_X = 11.55
BORE_Y = 11.72
SHIELD_HINGE = (0, 5.95, -3.05)
SHIELD_RAKE = 26
FOLD_HEIGHT = 14.90
FOLD_AXIS = (
    0,
    SHIELD_HINGE[1] + (FOLD_HEIGHT - SHIELD_HINGE[1]) * cos(radians(SHIELD_RAKE)),
    SHIELD_HINGE[2] + (FOLD_HEIGHT - SHIELD_HINGE[1]) * sin(radians(SHIELD_RAKE)),
)


def faceted_disc(g, bone, label, center, radius, depth, material, axis, sides=8):
    """Crossed bars give the wheel and tube a clean faceted outline."""
    normal = "xyz".index(axis)
    across, vertical = (normal + 1) % 3, (normal + 2) % 3
    for i in range(sides // 2):
        extents = [0, 0, 0]
        extents[normal] = depth / 2 - .009 * i
        extents[across] = radius
        extents[vertical] = radius * tan(radians(180 / sides))
        start = tuple(value - extent for value, extent in zip(center, extents))
        end = tuple(value + extent for value, extent in zip(center, extents))
        g.box(bone, f"{label}_{i}", start, end, material,
              axis=axis, angle=360 * i / sides, pivot=center)


def wheel(g, side, sign):
    bone = f"wheel_{side}"
    x = sign * WHEEL_X
    center = (x, AXLE_Y, AXLE_Z)
    g.bone(bone, center, "hull")
    faceted_disc(g, bone, f"{bone}_tread", center, AXLE_Y, 2.38, "tread", "x", sides=12)
    faceted_disc(g, bone, f"{bone}_sidewall", center, 5.89, 2.94, "rubber", "x", sides=12)
    faceted_disc(g, bone, f"{bone}_pressed_disc", center, 4.43, 3.02, "disc", "x", sides=12)
    hub = (x + sign * 1.37, AXLE_Y, AXLE_Z)
    faceted_disc(g, bone, f"{bone}_cap", hub, 1.35, .56, "hub", "x")


def trail(g, side, sign):
    bone = f"trail_{side}"
    x = 3.60 * sign
    pivot = (x, 4.80, 3.90)
    g.bone(bone, pivot, "hull")
    g.box(bone, f"{bone}_shoulder", (4.76 * sign - 1.07, 2.88, 5.04),
          (4.76 * sign + 1.07, 4.56, 10.80), "frame", axis="x", angle=19)
    for part, width, y0, y1, z0, z1, material in (
        ("hinge", 2.87, 3.36, 6.26, 2.18, 6.67, "casting"),
        ("tube", 1.78, 1.68, 3.61, 9.20, 28.89, "frame"),
        ("collar", 1.93, 1.62, 3.80, 10.05, 10.91, "casting"),
        ("shoe", 2.27, 0, 1.96, 27.51, 31.50, "wear"),
        ("spade", 2.58, .12, 2.54, 30.51, 31.55, "casting"),
        ("handle", .59, 3.40, 4.00, 25.3, 29.09, "wear"),
    ):
        g.box(bone, f"{bone}_{part}", (x - width / 2, y0, z0), (x + width / 2, y1, z1),
              material, axis="y", angle=16 * sign, pivot=pivot)


def shield(g):
    def plate(label, x0, x1, y0, y1, z0=-3.23, z1=-2.87, material="shield"):
        g.box("shield", label, (x0, y0, z0), (x1, y1, z1),
              material, axis="x", angle=SHIELD_RAKE, pivot=SHIELD_HINGE)

    def upper_plate(label, x0, x1, top):
        rake = 35
        _, y, z = FOLD_AXIS
        span = (top - FOLD_HEIGHT) * cos(radians(SHIELD_RAKE)) / cos(radians(rake))
        g.box("shield", label, (x0, y - .06, z - .18), (x1, y + span, z + .18),
              "shield", axis="x", angle=rake, pivot=FOLD_AXIS)

    plate("shield_bottom", -10.20, 10.20, 5.95, 9.45)
    plate("shield_left", -10.20, -1.41, 9.45, FOLD_HEIGHT)
    plate("shield_right", 1.41, 10.20, 9.45, FOLD_HEIGHT)
    for name, x0, x1, top in (
        ("crest_l", -6.64, -1.12, 20.08),
        ("notch_l", -1.12, -.70, 19.71),
        ("notch", -.70, .70, 19.35),
        ("notch_r", .70, 1.12, 19.71),
        ("crest_r", 1.12, 6.64, 20.08),
    ):
        upper_plate(f"shield_{name}", x0, x1, top)
    # The angled shoulders follow the diagonal cut in the thin tilted sheet.
    for i, (x0, x1, top) in enumerate((
        (6.64, 7.53, 19.58), (7.53, 8.42, 18.72),
        (8.42, 9.31, 17.86), (9.31, 10.20, 17.00),
    )):
        upper_plate(f"shield_cut_l_{i}", -x1, -x0, top)
        upper_plate(f"shield_cut_r_{i}", x0, x1, top)

    plate("sight_shutter", -4.68, -2.81, 12.48, 14.84, -3.48, -3.13, "shutter")
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((.63 * sign, 8.20 * sign))
        g.box("shield", f"skirt_{side}", (x0, 3.02, -3.24), (x1, 5.85, -2.87),
              "apron", axis="x", angle=8, pivot=SHIELD_HINGE)
        x0, x1 = sorted((5.98 * sign, 7.25 * sign))
        g.box("shield", f"skirt_hinge_{side}", (x0, 5.57, -3.45), (x1, 6.16, -2.83), "casting")
        x0, x1 = sorted((5.78 * sign, 6.15 * sign))
        g.box("shield", f"shield_stay_{side}", (x0, 7.15, -.8), (x1, 14.60, -.47),
              "casting", axis="x", angle=-24)


def build(g):
    g.bone("root")
    g.bone("hull")
    g.bone("barrel", (0, BORE_Y, 1.12), "hull")
    g.bone("shield", SHIELD_HINGE, "hull")
    g.box("hull", "axle_beam", (-11.8, 5.45, -.45), (11.8, 7.18, 1.43), "wear")
    g.box("hull", "central_carriage", (-4.6, 4.76, -1.74), (4.6, 8.34, 5.10), "frame")
    g.box("hull", "saddle", (-3.02, 7.84, -1.84), (3.02, 9.56, 3.88), "casting")
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((2.11 * sign, 3.56 * sign))
        g.box("hull", f"trunnion_cheek_{side}", (x0, 8.44, -.77), (x1, 12.52, 2.89), "frame")
        x0, x1 = sorted((6.0 * sign, 9.74 * sign))
        g.box("hull", f"axle_case_{side}", (x0, 4.69, -1.09), (x1, 8.13, 2.02), "casting")
        trail(g, side, sign)
        wheel(g, side, sign)
    shield(g)

    g.box("barrel", "cradle", (-1.76, 8.99, -9.05), (1.76, 10.66, 4.32), "casting")
    g.box("barrel", "rear_housing", (-1.95, 10.05, 1.60), (1.95, 13.36, 6.45), "frame")
    g.box("barrel", "rear_face", (-1.59, 10.48, 6.38), (1.59, 12.95, 6.86), "wear")
    g.box("hull", "sight_post", (-3.91, 11.26, .55), (-3.13, 13.43, 1.39), "casting")
    g.box("hull", "sight_case", (-4.02, 13.04, -.17), (-3.07, 13.91, 2.36), "wear")
    for name, front, rear, radius, material in (
        ("rear_tube", -6.88, 2.15, 1.16, "tube"),
        ("tube_step", -12.24, -6.69, .93, "tube"),
        ("front_tube", -23.19, -12.12, .72, "tube"),
        ("plain_muzzle", -23.50, -23.07, .72, "muzzle"),
    ):
        center = (0, BORE_Y, (rear + front) / 2)
        faceted_disc(g, "barrel", name, center, radius, rear - front, material, "z")


PALETTE = {
    "shield": (103, 112, 110),
    "apron": (84, 94, 93),
    "shutter": (90, 100, 98),
    "frame": (88, 98, 96),
    "casting": (76, 86, 84),
    "tube": (80, 90, 88),
    "muzzle": (97, 104, 101),
    "disc": (91, 101, 99),
    "hub": (106, 113, 107),
    "tread": (53, 55, 52),
    "rubber": (63, 66, 61),
    "wear": (64, 71, 67),
}


def paint(sample, rng):
    material = sample.cube.material
    x, y, z = sample.point
    edge = min(sample.u, sample.v, 1 - sample.u, 1 - sample.v)
    color = PALETTE[material]
    tone = 5 if sample.face == "up" else -6 if sample.face == "down" else 0
    if material == "shield":
        if abs(y - FOLD_AXIS[1]) < .36:
            tone -= 12
        elif y > FOLD_AXIS[1]:
            tone += 6
        elif y < 8.9:
            tone -= 5
        if abs(x) > 9.9 or y > 18.35:
            tone += 7
        if any(hypot(abs(x) - 8.15, y - pin_y) < .36 for pin_y in (7.24, 11.28, 14.52)):
            tone -= 28
    elif material == "shutter" and sample.face == "north":
        if .21 < sample.u < .79 and .38 < sample.v < .67:
            tone -= 39
    elif material in ("disc", "rubber") and sample.face in ("east", "west"):
        radius = hypot(y - AXLE_Y, z - AXLE_Z)
        if material == "disc":
            tone += 14 if radius > 3.86 else -14 if radius > 2.38 else 3
            if any(hypot(y - AXLE_Y - dy, z - AXLE_Z - dz) < .32
                   for dy, dz in ((1.68, 0), (0, 1.68), (-1.68, 0), (0, -1.68))):
                tone -= 24
        elif 5.10 < radius < 5.37:
            tone -= 12
    elif material == "tread":
        turn = atan2(y - AXLE_Y, z - AXLE_Z) / (2 * pi)
        if (24 * turn + .2 * (abs(x) - WHEEL_X)) % 1 < .25:
            tone -= 9
    elif material == "muzzle" and sample.face == "north" and hypot(x, y - BORE_Y) < .36:
        color = (32, 38, 35)
    elif material in ("frame", "casting", "wear") and edge < .08:
        tone += 5
    if edge < .13 and rng.randrange(23) == 0:
        tone += 5
    return tuple(channel + tone for channel in color)
