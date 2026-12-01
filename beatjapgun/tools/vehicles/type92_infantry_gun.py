"""Type 92 with iron-tyred wooden wheels and the trails spread."""

from math import atan2, cos, pi, radians, sin, sqrt, tan

SPEC = {
    "zh_cn": "九二式步兵炮",
    "en_us": "Type 92 Battalion Gun",
    "preview_title": "Type 92 Battalion Gun",
    "preview_subtitle": "70 MM / SPLIT TRAILS / WOODEN SPOKES",
    "texture_size": 512,
    "texels_per_unit": 4,
    "seed": 920070,
}

AXLE_Y = 5.49
AXLE_Z = -8.0
TRUNNION = (0, 9.80, -7.40)


def octagon(g, bone, name, center, radius, depth, material, axis):
    """Crossed cuboids give small round fittings a clipped profile."""
    along = "xyz".index(axis)
    for index, angle in enumerate((0, 45, 90, 135)):
        half = [0.0, 0.0, 0.0]
        half[along] = depth / 2 - index * .005
        half[(along + 1) % 3] = radius
        half[(along + 2) % 3] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{index + 1}",
              tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def wheel(g, side, sign):
    bone = f"wheel_{side}"
    x, y, z = center = (6.50 * sign, AXLE_Y, AXLE_Z)
    g.bone(bone, center, "hull")

    # Flat iron treads read as a continuous ring. Open gaps keep the wood spokes legible.
    tangent = tan(pi / 12)
    for index in range(12):
        angle = index * 30
        rim_half = .47 - index * .002
        g.box(bone, f"{side}_rim_{index + 1:02}",
              (x - rim_half, y + 4.82, z - AXLE_Y * tangent),
              (x + rim_half, y + AXLE_Y, z + AXLE_Y * tangent), "rim",
              axis="x", angle=angle, pivot=center)
        g.box(bone, f"{side}_spoke_{index + 1:02}",
              (x - .25, y + .67, z - .23), (x + .25, y + 5.02, z + .23),
              "wood", axis="x", angle=angle + 15, pivot=center)

    octagon(g, bone, f"{side}_hub", center, .97, 1.45, "hub", "x")
    octagon(g, bone, f"{side}_axle_cap", (x + .73 * sign, y, z),
            .43, .41, "fittings", "x")


def trail(g, side, sign):
    bone = f"trail_{side}"
    x, y, z = pivot = (2.28 * sign, 4.15, -2.70)
    angle = 15 * sign
    g.bone(bone, pivot, "hull")

    # All trail parts share the same yaw about their own hinge.
    def box(name, half_width, y0, y1, z0, z1, material, offset=0):
        g.box(bone, f"{side}_{name}", (x + offset - half_width, y0, z0),
              (x + offset + half_width, y1, z1), material,
              axis="y", angle=angle, pivot=pivot)

    box("hinge", .81, 2.92, 5.12, -3.66, -.62, "fittings")
    box("trail", .64, 1.50, 3.34, -1.72, 17.28, "trail")
    box("trail_shoulder", .76, 1.34, 3.78, -1.84, 5.10, "painted")
    box("spade_neck", .69, .65, 2.02, 15.00, 19.16, "trail")
    box("spade", 1.08, .03, 1.42, 17.64, 19.43, "fittings")
    box("grab_bar", .81, 2.53, 2.85, 17.55, 17.90, "fittings")
    for direction in (-1, 1):
        box(f"grab_mount_{direction + 2}", .16, 1.66, 2.59, 17.40, 17.89,
            "fittings", .65 * direction)


def shield(g):
    # A tall, narrow plate sits between the wheels, with a slot centrally above the tube.
    g.bone("shield", (0, 6.55, -9.15), "hull")
    front, back = -9.30, -8.93
    g.box("shield", "shield_apron", (-4.90, 5.56, front), (4.90, 7.44, back), "shield")
    g.box("shield", "shield_left", (-4.90, 7.44, front), (-1.16, 14.33, back), "shield")
    g.box("shield", "shield_right", (1.16, 7.44, front), (4.90, 14.33, back), "shield")
    g.box("shield", "shield_bridge", (-1.16, 13.61, front), (1.16, 14.33, back), "shield")
    g.box("shield", "shield_slide", (-1.14, 10.45, -9.05), (1.14, 12.82, -8.76), "slide")
    for side, x in (("l", -1.20), ("r", 1.20)):
        g.box("shield", f"slide_guide_{side}", (x - .14, 8.58, -9.40),
              (x + .14, 13.59, -9.00), "fittings")
    for side, x in (("l", -3.80), ("r", 3.80)):
        g.box("shield", f"shield_brace_{side}", (x - .24, 7.19, -10.41),
              (x + .24, 7.55, -6.61), "fittings", axis="x", angle=76)


def gun(g):
    g.bone("barrel", TRUNNION, "hull")
    octagon(g, "barrel", "tube", (0, 9.80, -9.42), .88, 9.22, "tube", "z")
    octagon(g, "barrel", "breech_jacket", (0, 9.80, -4.33), 1.28, 4.65, "painted", "z")
    octagon(g, "barrel", "muzzle_rim", (0, 9.80, -13.92), 1.00, .72, "muzzle", "z")
    g.box("barrel", "cradle", (-.93, 7.51, -13.45), (.93, 9.01, -3.03), "trail")
    octagon(g, "barrel", "cradle_nose", (0, 8.24, -13.26),
            .72, 1.22, "fittings", "z")
    g.box("barrel", "breech_cap", (-.94, 8.87, -2.09), (.94, 10.76, -1.68), "fittings")
    g.box("barrel", "sight_mount", (-2.11, 9.92, -6.56), (-1.12, 11.25, -4.94), "fittings")


def build(g):
    g.bone("root")
    g.bone("hull")
    g.box("hull", "axle", (-6.12, 4.94, -8.63), (6.12, 6.02, -7.37), "fittings")
    g.box("hull", "carriage", (-3.22, 3.77, -9.42), (3.22, 6.21, -2.67), "trail")
    g.box("hull", "saddle", (-2.34, 5.93, -9.14), (2.34, 7.78, -4.58), "painted")
    for side, sign in (("l", -1), ("r", 1)):
        x = 1.82 * sign
        g.box("hull", f"cheek_{side}", (x - .48, 6.90, -8.86),
              (x + .48, 10.37, -5.59), "painted")
        octagon(g, "hull", f"trunnion_{side}", (x + .37 * sign, *TRUNNION[1:]),
                .77, .57, "hub", "x")
        wheel(g, side, sign)
        trail(g, side, sign)
    g.box("hull", "handwheel_stem", (2.05, 7.06, -5.21), (3.65, 7.62, -4.63), "fittings")
    octagon(g, "hull", "handwheel", (3.62, 7.34, -4.92), .95, .31, "fittings", "x")
    shield(g)
    gun(g)


PALETTE = {
    "shield": (137, 129, 78),
    "slide": (120, 115, 73),
    "painted": (130, 123, 76),
    "trail": (109, 106, 68),
    "tube": (112, 112, 76),
    "muzzle": (109, 106, 72),
    "hub": (115, 111, 69),
    "wood": (130, 113, 72),
    "rim": (63, 66, 54),
    "fittings": (79, 79, 59),
}


def paint(sample, rng, *, captured=False):
    cube, face, (x, y, z) = sample.cube, sample.face, sample.point
    u, v = sample.u, sample.v
    material = cube.material
    color = PALETTE[material]
    shade = {"up": 8, "down": -12}.get(face, 0)
    grain = sin(2.7 * x + 3.9 * y + 2.1 * z) + sin(5.3 * x - 2.4 * y + 3.2 * z)
    field = sin(.94 * x + .62 * y + .52 * z) + cos(.48 * x - 1.1 * y + .25 * z)
    edge = min(u, v, 1 - u, 1 - v)
    shade += 2 * (field > .58) + rng.randint(-1, 1)

    if material == "shield" and face in ("north", "south"):
        # One color field across the wings and apron, including the artificial join.
        border = abs(x) > 4.70 or y < 5.76 or y > 14.13
        shade += 10 * border - 5 * (y < 6.13 and not border)
        for fastener_x in (-4.25, 4.25):
            for fastener_y in (6.43, 12.65):
                if (x - fastener_x) ** 2 + (y - fastener_y) ** 2 < .23 ** 2:
                    color = PALETTE["fittings"]
        if captured and face == "north" and cube.name == "shield_left":
            # Center the brushed star on a single wing, outside the barrel opening.
            sx, sy = x + 3.05, y - 11.37
            angle = (atan2(sx, sy) + pi / 5) % (2 * pi / 5) - pi / 5
            radius = 1.63 / (cos(angle) + tan(2 * pi / 5) * abs(sin(angle)))
            if sx * sx + sy * sy < (radius + .035 * grain) ** 2:
                color = (155, 45, 36)
        if border and grain > (1.18 if captured else 1.77):
            color = (93, 87, 63)
    elif material == "muzzle" and face == "north":
        r2 = x * x + (y - TRUNNION[1]) ** 2
        if r2 < .56 ** 2:
            color, shade = (35, 34, 29), 0
        elif r2 < .78 ** 2:
            color = (154, 145, 108)
    elif material == "wood":
        radial = (y - AXLE_Y) ** 2 + (z - AXLE_Z) ** 2
        shade += 7 * (radial > 17) - 6 * (radial < 2)
    elif material == "rim":
        shade += 13 * (face == "up") + 10 * (edge < .15)
    elif material in ("trail", "painted", "tube", "slide"):
        shade += 5 * (edge < .07)
        if material == "trail" and face in ("east", "west") and v > .75:
            shade -= 9
        if edge < .17 and grain > (1.08 if captured else 1.82):
            color = (95, 91, 67)

    if captured and material != "muzzle":
        shade -= 5
        if material in ("shield", "trail", "painted", "tube", "slide") and field < -1.40:
            shade -= 9
    return tuple(max(0, min(255, channel + shade)) for channel in color)
