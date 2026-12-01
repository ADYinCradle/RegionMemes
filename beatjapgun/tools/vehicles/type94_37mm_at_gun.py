"""Type 94 steel-wheel variant, posed with its split trails open."""

from math import cos, hypot, radians, sin, sqrt, tan


SPEC = {
    "zh_cn": "九四式三十七粍速射炮",
    "en_us": "Type 94 37 mm Gun",
    "preview_subtitle": "PERFORATED STEEL WHEELS / JAPANESE ARMY",
    "texture_size": 256,
    "texels_per_unit": 1.85,
    "seed": 940037,
}

AXLE_Y = 6.03
AXLE_Z = .25
BORE_Y = 10.25
SHIELD_MOUNT = (0, 6.65, -1.65)


def barrel_section(g, name, z0, z1, radius, material):
    center = (0, BORE_Y, (z0 + z1) / 2)
    narrow = radius * (sqrt(2) - 1)
    for i, angle in enumerate((0, 45, 90, 135)):
        offset = .008 * i
        g.box("barrel", f"{name}_{i}", (-radius, BORE_Y - narrow, z0 + offset),
              (radius, BORE_Y + narrow, z1 - offset), material,
              axis="z", angle=angle, pivot=center)


def steel_wheel(g, side, sign):
    bone = f"wheel_{side}"
    x = sign * 8.43
    g.bone(bone, (x, AXLE_Y, AXLE_Z), "hull")
    for i in range(12):
        angle = 30 * i
        a = radians(angle)
        radius = AXLE_Y - .56
        y, z = AXLE_Y - radius * sin(a), AXLE_Z + radius * cos(a)
        half_span = AXLE_Y * tan(radians(15))
        half_width = .83 + .012 * (i % 2)
        g.box(bone, f"{bone}_rim_{i:02}", (x - half_width, y - half_span, z - .56),
              (x + half_width, y + half_span, z + .56), "rim", axis="x", angle=angle)

    # Pressed steel web. The spaces between the webs are open in all views.
    for i in range(12):
        angle = i * 30 + 15
        a = radians(angle)
        y, z = AXLE_Y - 3.19 * sin(a), AXLE_Z + 3.19 * cos(a)
        g.box(bone, f"{bone}_web_{i}", (x - .40, y - .64, z - 2.06),
              (x + .40, y + .64, z + 2.06), "web", axis="x", angle=angle)
    for label, center, half_width, radius, material in (
        ("flange", x, .61, 1.68, "web"),
        ("cap", x + sign * .62, .47, .86, "hub"),
    ):
        for i, angle in enumerate((0, 45, 90, 135)):
            depth = half_width - .012 * i
            narrow = radius * (sqrt(2) - 1)
            g.box(bone, f"{bone}_{label}_{i}", (center - depth, AXLE_Y - radius, AXLE_Z - narrow),
                  (center + depth, AXLE_Y + radius, AXLE_Z + narrow), material,
                  axis="x", angle=angle)


def trail(g, side, sign):
    bone = f"trail_{side}"
    x = sign * 2.55
    pivot = (x, 4.35, 2.8)
    g.bone(bone, pivot, "hull")
    # A pitched shoulder leads from the hinge casting into each low rail.
    g.box(bone, f"{bone}_shoulder", (3.45 * sign - .89, 2.83, 4.07),
          (3.45 * sign + .89, 4.32, 9.03), "frame", axis="x", angle=17)
    for part, width, y0, y1, z0, z1, material in (
        ("hinge", 2.34, 3.05, 5.68, 1.6, 5.15, "cast"),
        ("beam", 1.36, 1.34, 3.10, 7.64, 24.95, "frame"),
        ("strap", 1.53, 1.25, 3.25, 8.54, 9.32, "cast"),
        ("spade", 2.15, 0, 1.93, 24.3, 26.45, "shoe"),
        ("spade_flange", 2.37, .35, 2.22, 25.61, 26.09, "frame"),
    ):
        g.box(bone, f"{bone}_{part}", (x - width / 2, y0, z0), (x + width / 2, y1, z1),
              material, axis="y", angle=14 * sign, pivot=pivot)


def build(g):
    g.bone("root")
    g.bone("hull")
    g.bone("barrel", (0, BORE_Y, .95), "hull")
    g.bone("shield", SHIELD_MOUNT, "hull")

    g.box("hull", "axle_beam", (-8.43, AXLE_Y - .69, -.42),
          (8.43, AXLE_Y + .69, .92), "axle")
    g.box("hull", "carriage", (-3.55, 4.5, -1.55), (3.55, 7.37, 4.72), "frame")
    g.box("hull", "saddle", (-2.85, 6.52, -1.0), (2.85, 8.50, 2.23), "cast")
    for side, sign in (("l", -1), ("r", 1)):
        xa, xb = sorted((1.80 * sign, 2.78 * sign))
        g.box("hull", f"trunnion_cheek_{side}", (xa, 7.83, -.35), (xb, 11.10, 2.04), "frame")
        trail(g, side, sign)
        steel_wheel(g, side, sign)

    # One upright shield built around the square gun and sight apertures.
    for name, x0, x1, y0, y1 in (
        ("lower", -6.45, 6.45, 6.65, 8.55),
        ("left", -6.45, -3.75, 8.55, 14.10),
        ("sight_bridge", -2.73, -1.02, 8.55, 14.10),
        ("under_sight", -3.75, -2.73, 8.55, 11.35),
        ("above_sight", -3.75, -2.73, 12.37, 14.10),
        ("right", 1.02, 6.45, 8.55, 14.10),
        ("top", -6.45, 6.45, 14.10, 16.00),
    ):
        g.box("shield", f"shield_{name}", (x0, y0, -1.81), (x1, y1, -1.49),
              "plate", axis="x", angle=4, pivot=SHIELD_MOUNT)
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((4.85 * sign, 5.28 * sign))
        g.box("shield", f"shield_bracket_{side}", (x0, 6.64, -1.51), (x1, 10.02, 1.04),
              "frame", axis="x", angle=-24)

    g.box("barrel", "cradle", (-1.55, 8.12, -8.67), (1.55, 9.28, 3.25), "cast")
    g.box("barrel", "shield_slide", (-1.14, 8.40, -.48), (1.14, 13.66, .03), "cast")
    g.box("barrel", "rear_housing", (-1.63, 8.71, 1.56), (1.63, 11.92, 5.38), "frame")
    g.box("barrel", "rear_face", (-1.24, 9.12, 5.30), (1.24, 11.53, 5.68), "axle")
    g.box("hull", "sight_post", (-3.50, 9.14, .63), (-2.94, 11.87, 1.24), "cast")
    g.box("hull", "sight_case", (-3.66, 11.55, -1.22), (-2.76, 12.19, 1.60), "axle")
    barrel_section(g, "breech_band", -5.25, 2.02, 1.02, "tube")
    barrel_section(g, "tube_shoulder", -10.10, -5.03, .86, "tube")
    barrel_section(g, "tube", -20.15, -9.91, .66, "tube")
    barrel_section(g, "muzzle", -20.40, -20.13, .66, "muzzle")


PALETTE = {
    "plate": (140, 129, 82),
    "olive": (119, 119, 78),
    "frame": (119, 115, 75),
    "cast": (103, 105, 70),
    "tube": (102, 103, 70),
    "muzzle": (111, 111, 76),
    "web": (123, 119, 78),
    "hub": (139, 130, 87),
    "rim": (93, 93, 73),
    "shoe": (87, 84, 64),
    "axle": (75, 79, 59),
}


def paint(sample, rng):
    material = sample.cube.material
    x, y, _ = sample.point
    edge = min(sample.u, sample.v, 1 - sample.u, 1 - sample.v)
    color = PALETTE[material]
    tone = 5 if sample.face == "up" else -5 if sample.face == "down" else 0
    if material == "plate":
        # Broad faded olive over khaki. World coordinates keep cut plates aligned.
        if x + 1.65 * sin((y - 7) * .6) < -1.25 or y + 1.55 * cos(x * .5) < 8.4:
            color = PALETTE["olive"]
        if abs(x) > 6.12 or y > 15.63:
            tone += 8
        if y < 7.30:
            tone -= 8
        if any(hypot(abs(x) - 5.03, y - height) < .31 for height in (7.6, 12.8)):
            tone -= 25
    elif material == "muzzle" and sample.face == "north" and hypot(x, y - BORE_Y) < .34:
        color = (38, 40, 32)
    elif material == "rim":
        tone += 7 if sample.face in ("east", "west") else -4
    elif material in ("frame", "cast", "shoe") and edge < .08:
        tone += 5
    if edge < .13 and rng.randrange(19) == 0:
        tone += 5
    return tuple(channel + tone for channel in color)
