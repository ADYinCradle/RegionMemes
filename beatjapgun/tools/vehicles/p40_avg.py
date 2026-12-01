"""Early AVG Tomahawk with shark-mouth nose art and Chinese roundels."""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt

SPEC = {
    "zh_cn": "P-40 飞虎队战斗机",
    "en_us": "P-40 Flying Tigers",
    "preview_title": "Curtiss P-40 Tomahawk",
    "preview_subtitle": "AMERICAN VOLUNTEER GROUP / CHINA–BURMA, 1941–42",
    "texture_size": 1024,
    "texels_per_unit": 2.2,
    "seed": 4001941,
}

# National Naval Aviation Museum, P-40B: span 37 ft 4 in, length 31 ft 8 in,
# height 12 ft 4 in. The static pose is parked on all three tires.
HALF_SPAN = 91.0336
PROP_HUB = (0, 33.76, -54.1)
TAIL_END = 96.7152


def profile_bar(g, bone, name, width, a, b, depth, material, x=0):
    """Extrude a sloped rectangular section across X between (Z, Y) stations."""
    za, ya = a
    zb, yb = b
    z, y = (za + zb) / 2, (ya + yb) / 2
    half = hypot(zb - za, yb - ya) / 2
    g.box(bone, name, (x - width / 2, y - depth / 2, z - half),
          (x + width / 2, y + depth / 2, z + half), material,
          axis="x", angle=-degrees(atan2(yb - ya, zb - za)))


def plan_bar(g, bone, name, sign, a, b, inset, y, thickness, material):
    """Place one planform edge at A–B, extending the plate by inset into the wing."""
    xa, za = a
    xb, zb = b
    dx, dz = xb - xa, zb - za
    length = hypot(dx, dz)
    x = sign * ((xa + xb) / 2 - dz / length * inset / 2)
    z = (za + zb) / 2 + dx / length * inset / 2
    g.box(bone, name, (x - length / 2, y - thickness / 2, z - abs(inset) / 2),
          (x + length / 2, y + thickness / 2, z + abs(inset) / 2), material,
          axis="y", angle=-sign * degrees(atan2(dz, dx)))


def drum(g, bone, name, center, radius, depth, material, axis):
    """Four bars give the spinner, hubcaps and tires a regular octagonal outline."""
    ai = "xyz".index(axis)
    u, v = (ai + 1) % 3, (ai + 2) % 3
    for i, angle in enumerate((0, 45, 90, 135)):
        extent = [0., 0., 0.]
        extent[ai] = depth / 2 - .012 * i
        extent[u], extent[v] = radius, radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i}", tuple(c - e for c, e in zip(center, extent)),
              tuple(c + e for c, e in zip(center, extent)), material,
              axis=axis, angle=angle, pivot=center)


def bevel_bar(g, bone, name, z0, z1, a, b, depth, material):
    """Skin a longitudinal chamfer between two points in the X–Y section."""
    xa, ya = a
    xb, yb = b
    x, y = (xa + xb) / 2, (ya + yb) / 2
    half = hypot(xb - xa, yb - ya) / 2 + .1
    g.box(bone, name, (x - half, y - depth / 2, z0),
          (x + half, y + depth / 2, z1), material,
          axis="z", angle=degrees(atan2(yb - ya, xb - xa)))


def cowling(g):
    hull = "hull"
    # Slender Allison cowling with a shallow raised crown and broad cheeks.
    drum(g, hull, "nose_collar", (0, 33.76, -50.7), 5.25, 4.3, "nose", "z")
    profile_bar(g, hull, "engine_cheeks", 14.8, (-51.65, 32.2), (-15.6, 32.7), 10.8, "nose")
    g.box(hull, "engine_crown", (-4.68, 35.9, -48.7), (4.68, 40.65, -13.6), "nose")
    profile_bar(g, hull, "forward_deck", 9.2, (-52.7, 37.65), (-48.6, 40.05), 1.0, "nose")

    # A recessed radiator face sits behind a complete, hollow intake lip.
    ring = [(-5.9, 29.3), (5.9, 29.3), (8.1, 26.4), (8.1, 22.5),
            (5.9, 19.65), (-5.9, 19.65), (-8.1, 22.5), (-8.1, 26.4)]
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        bevel_bar(g, hull, f"intake_lip_{i}", -51.55 + .014 * i, -39.55,
                  a, b, 1.28, "nose")
    g.box(hull, "radiator_core", (-7.7, 20.2, -47.5), (7.7, 28.55, -46.1), "radiator")
    for i, x in enumerate((-2.52, 2.52)):
        g.box(hull, f"radiator_splitter_{i}", (x - .28, 20.4, -49.95),
              (x + .28, 28.78, -47.29), "duct")
    profile_bar(g, hull, "chin_rear", 15.45, (-40.22, 23.7), (-25.8, 24.65), 7.55, "nose")
    profile_bar(g, hull, "chin_exit", 14.55, (-26.4, 25.55), (-16.5, 26.85), 6.5, "nose")
    g.box(hull, "cooling_flap", (-5.12, 20.47, -29.7), (5.12, 21.25, -25.58), "duct")

    for name, side in (("l", -1), ("r", 1)):
        bevel_bar(g, hull, f"engine_shoulder_{name}", -47.6, -14.1,
                  (side * 7.15, 36.85), (side * 4.55, 40.25), 1.35, "nose")
        xa, xb = sorted((side * 7.14, side * 8.04))
        g.box(hull, f"exhaust_recess_{name}", (xa, 35.48, -30.7),
              (xb, 36.96, -18.0), "exhaust")
        for i, z in enumerate((-29.7, -25.82, -21.94)):
            profile_bar(g, hull, f"exhaust_{name}_{i}", 1.23,
                        (z, 36.38), (z + 2.12, 35.88), 1.08, "stack", x=side * 7.89)
        xa, xb = sorted((side * 3.15, side * 4.5))
        g.box(hull, f"cowl_channel_{name}", (xa, 40.3, -45.4),
              (xb, 41.05, -34.4), "duct")


def airframe(g):
    hull = "hull"
    profile_bar(g, hull, "cockpit_belly", 15.8, (-17.25, 26.95), (22.65, 23.1), 13.0, "skin")
    profile_bar(g, hull, "cockpit_deck", 14.6, (-17.4, 35.2), (26.1, 32.4), 8.14, "skin")
    profile_bar(g, hull, "seat_deck", 10.7, (-13.7, 39.59), (31.3, 36.17), 3.28, "skin")
    # Long upper and lower runs converge on the tail instead of ending in a square step.
    for name, width, a, b, depth in (
        ("rear_cheeks", 10.85, (21., 23.9), (53.2, 19.0), 13.4),
        ("rear_spine", 8.55, (21.3, 32.1), (55.5, 26.1), 7.1),
        ("rear_keel", 8.22, (20.7, 17.42), (55.4, 12.0), 2.7),
        ("tail_tube", 6.8, (50., 18.75), (73.5, 15.26), 11.9),
        ("tail_spine", 5.6, (53., 25.6), (75., 20.4), 6.9),
        ("tail_keel", 5.55, (53.5, 11.38), (74.7, 9.2), 2.),
        ("tail_fairing", 4.32, (71.6, 14.85), (89.7, 12.77), 9.7),
        ("tail_cone", 2.8, (87.0, 12.92), (95.5, 12.73), 4.55),
    ):
        profile_bar(g, hull, name, width, a, b, depth, "skin")

    for name, side in (("l", -1), ("r", 1)):
        bevel_bar(g, hull, f"cockpit_shoulder_{name}", -13.75, 9.85,
                  (side * 7.23, 38.0), (side * 5.11, 40.4), 1.5, "skin")
        bevel_bar(g, hull, f"rear_cockpit_shoulder_{name}", 9.75, 29.75,
                  (side * 6.99, 35.95), (side * 4.86, 37.96), 1.65, "skin")
        for i, (a, b, y, height) in enumerate((
            ((7.94, 21.25), (5.22, 53.1), 23.05, 10.0),
            ((5.25, 52.7), (3.22, 74.2), 18.58, 8.76),
            ((3.24, 73.9), (1.85, 91.9), 14.31, 6.86),
        )):
            plan_bar(g, hull, f"rear_side_{name}_{i}", side, a, b, 3.2, y, height, "skin")

    # Framed greenhouse, raked front windscreen, and the early glazed rear scallops.
    profile_bar(g, hull, "windscreen", 10.5, (-5.4, 39.24), (.8, 47.12), 1.22, "glass")
    profile_bar(g, hull, "canopy_side", 11.55, (-1.65, 43.31), (14.85, 42.13), 7.42, "glass")
    profile_bar(g, hull, "canopy_roof", 7.6, (.45, 47.36), (14.0, 46.37), 2.44, "glass")
    profile_bar(g, hull, "rear_canopy", 10.4, (13.7, 44.28), (25.1, 37.3), 4.35, "rear_glass")
    for name, side in (("l", -1), ("r", 1)):
        bevel_bar(g, hull, f"canopy_corner_{name}", .65, 13.95,
                  (side * 5.5, 45.51), (side * 3.76, 47.22), .88, "glass")
    g.box(hull, "radio_mast", (-.37, 36.65, 26.0), (.37, 43.54, 26.85),
          "duct", axis="x", angle=10)


def main_wing(g, name, sign):
    hull = "hull"
    aileron = f"aileron_{name}"
    g.bone(aileron, (sign * 66.5, 24.0, 14.25), hull)
    # Broad roots, swept trailing edges, and clipped, rounded tips. Airfoil thickness
    # decreases across the three structural spans, whose centers rise outboard.
    spans = (
        ("inner", (7, -14.2), (26, -12.55), (7, 35.5), (26, 29.25), 22.05, 3.45, 40.8, -22.0),
        ("middle", (25.5, -12.62), (50.6, -8.84), (24.4, 29.5), (51.5, 23.0),
         22.78, 2.83, 31.0, -15.9),
        ("outer", (48.3, -9.18), (79.4, -3.3), (48.6, 17.58), (84.35, 10.92),
         23.75, 2.22, 15.0, -13.6),
    )
    for label, front_a, front_b, rear_a, rear_b, y, thick, chord, inset in spans:
        plan_bar(g, hull, f"wing_{name}_{label}_leading", sign, front_a, front_b,
                 chord, y, thick, "wing")
        plan_bar(g, hull, f"wing_{name}_{label}_trailing", sign, rear_a, rear_b,
                 inset, y - .08, thick - .36, "wing")

    plan_bar(g, hull, f"wing_{name}_tip_fore", sign, (77.0, -3.76), (87.3, -.05),
             14.1, 24.47, 1.83, "wing")
    plan_bar(g, hull, f"wing_{name}_tip_chamfer", sign, (85.6, -.35), (89.9, 3.65),
             7.25, 24.66, 1.65, "wing")
    xa, xb = sorted((sign * 86.8, sign * HALF_SPAN))
    g.box(hull, f"wing_{name}_tip_cap", (xa, 23.98, 4.9), (xb, 25.62, 10.35), "wing")
    plan_bar(g, hull, f"wing_{name}_tip_aft", sign, (81.3, 17.26), (90.94, 10.24),
             -7.5, 24.37, 1.58, "wing")
    plan_bar(g, aileron, f"wing_{name}_aileron", sign, (48.58, 17.55), (84.2, 10.91),
             6.02, 23.57, 1.46, "control")

    # A spanwise spar carries the slight dihedral through the overlapping wing skins.
    xa, xb = sorted((sign * 9.25, sign * 89.7))
    g.box(hull, f"wing_{name}_spar", (xa, 22.43, 2.0), (xb, 23.64, 9.8),
          "wing", axis="z", angle=sign * 2.22)

    # Wing-root fairing follows the fuselage shoulder into the trailing fillet.
    plan_bar(g, hull, f"wing_{name}_root_fairing", sign, (10.9, -10.75), (6.12, 36.35),
             -4.65, 22.55, 5.18, "wing")
    xa, xb = sorted((sign * 21.25, sign * 28.37))
    g.box(hull, f"wheel_cuff_{name}", (xa, 18.95, -10.55), (xb, 22.25, 3.85), "underside")


def empennage(g):
    hull = "hull"
    g.bone("rudder", (0, 24.35, 87.4), hull)
    g.bone("elevator", (0, 14.2, 85.55), hull)

    profile_bar(g, hull, "fin_swept_leading", 2.06, (60.8, 20.55), (79.65, 37.75), 3.35, "skin")
    profile_bar(g, hull, "fin_swept_web", 2.2, (66.0, 21.15), (82.65, 34.3), 6.05, "skin")
    profile_bar(g, hull, "fin_root_fillet", 1.98, (62.6, 20.0), (81.1, 22.8), 5.0, "skin")
    profile_bar(g, hull, "fin_lower_web", 2.11, (68.7, 23.1), (79.7, 29.3), 6.3, "skin")
    g.box(hull, "fin_web", (-1.09, 13.8, 76.45), (1.09, 34.96, 87.27), "skin")
    profile_bar(g, hull, "fin_cap", 1.83, (78.8, 38.3), (86.45, 37.45), 2.6, "skin")
    profile_bar(g, hull, "fin_upper_web", 1.99, (79.6, 35.92), (86.95, 35.85), 3.25, "skin")
    g.box(hull, "rudder_hinge", (-.52, 14.0, 87.15), (.52, 37.4, 87.62), "duct")

    g.box("rudder", "rudder_root", (-.89, 12.25, 87.52), (.89, 34.7, 93.0), "tail_control")
    profile_bar(g, "rudder", "rudder_trailing", 1.53, (95.55, 13.05), (91.05, 35.0),
                2.35, "tail_control")
    profile_bar(g, "rudder", "rudder_round_top", 1.48, (87.4, 37.55), (91.35, 34.85),
                2.1, "tail_control")
    g.box("rudder", "rudder_upper_web", (-.72, 34.3, 87.48), (.72, 37.38, 90.2), "tail_control")
    g.box("rudder", "rudder_lower_tip", (-.55, 11.65, 91.5), (.55, 14.1, TAIL_END), "tail_control")

    for name, sign in (("l", -1), ("r", 1)):
        plan_bar(g, hull, f"tailplane_{name}_leading", sign, (1.8, 64.6), (27.2, 77.95),
                 9.1, 14.38, 2.12, "tailplane")
        plan_bar(g, hull, f"tailplane_{name}_web", sign, (2.3, 85.15), (26.7, 84.65),
                 -10., 14.28, 1.82, "tailplane")
        plan_bar(g, hull, f"tailplane_{name}_tip", sign, (26.1, 77.5), (29.8, 82.5),
                 2.8, 14.37, 1.45, "tailplane")
        plan_bar(g, "elevator", f"elevator_{name}", sign, (2.33, 85.12), (28.5, 84.58),
                 7.27, 14.11, 1.4, "control")
        plan_bar(g, "elevator", f"elevator_{name}_cap", sign, (27.75, 84.87), (25.1, 91.41),
                 1.1, 14.10, 1.36, "control")


def propeller(g):
    bone = "propeller"
    x, y, z = PROP_HUB
    g.bone(bone, PROP_HUB, "hull")
    for i, angle in enumerate((0, 120, 240)):
        g.box(bone, f"blade_root_{i}", (-1.18, y + 2.15, z - .62),
              (1.18, y + 10.05, z + .64), "blade", axis="z", angle=angle, pivot=PROP_HUB)
        g.box(bone, f"blade_{i}", (-1.81, y + 8.25, z - .45),
              (1.47, y + 24.3, z + .46), "blade", axis="z", angle=angle, pivot=PROP_HUB)
        g.box(bone, f"blade_tip_{i}", (-1.54, y + 23.95, z - .39),
              (1.07, y + 26.4, z + .41), "blade", axis="z", angle=angle, pivot=PROP_HUB)
    for i, (center_z, radius, depth) in enumerate((
        (-53.1, 4.87, 2.35), (-54.94, 4.0, 1.58), (-56.17, 2.88, 1.03),
        (-57.17, 1.59, 1.0936),
    )):
        drum(g, bone, f"spinner_{i}", (x, y, center_z), radius, depth, "spinner", "z")


def landing_gear(g):
    for name, side in (("l", -1), ("r", 1)):
        bone, x = f"gear_{name}", side * 24.8
        g.bone(bone, (x, 21.8, 1.45), "hull")
        profile_bar(g, bone, f"{bone}_leg", 2.45, (-.55, 6.0), (1.45, 22.35),
                    2.6, "strut", x=x - .37 * side)
        profile_bar(g, bone, f"{bone}_oleo", 2.69, (-.28, 9.0), (.37, 14.52),
                    2.8, "metal", x=x - .37 * side)
        profile_bar(g, bone, f"{bone}_door", .92, (-.82, 9.45), (1.81, 19.83),
                    6.05, "underside", x=x - 1.75 * side)
        drum(g, bone, f"{bone}_tire", (x, 6.0, 0), 6., 3.76, "rubber", "x")
        drum(g, bone, f"{bone}_hubcap", (x, 6.0, 0), 2.48, 4.19, "metal", "x")

    bone = "gear_tail"
    g.bone(bone, (0, 9.34, 82.25), "hull")
    profile_bar(g, bone, "tailwheel_fork", 1.72, (82.25, 9.65), (85.5, 2.15), 1.46, "strut")
    drum(g, bone, "tailwheel_tire", (0, 2.15, 85.35), 2.15, 1.88, "rubber", "x")
    drum(g, bone, "tailwheel_hub", (0, 2.15, 85.35), .82, 2.2, "metal", "x")


def build(g):
    g.bone("root")
    g.bone("hull")
    cowling(g)
    airframe(g)
    propeller(g)
    empennage(g)
    for name, sign in (("l", -1), ("r", 1)):
        main_wing(g, name, sign)
    landing_gear(g)


EARTH = (113, 87, 61)
GREEN = (67, 79, 56)
GREY = (155, 163, 155)
BLUE = (40, 64, 105)
IVORY = (237, 231, 209)
RED = (172, 40, 38)
INK = (26, 25, 24)
GLASS = (76, 110, 119)
COLORS = {
    "duct": (71, 74, 62), "exhaust": (66, 59, 49), "stack": (106, 82, 65),
    "spinner": (78, 75, 57), "blade": (47, 50, 48), "rubber": (52, 53, 50),
    "metal": (134, 141, 132), "strut": (108, 114, 102),
}


def camouflage(x, y, z):
    """Large curving dark-earth and dark-green patches projected across the skin."""
    a = sin(.076 * x + .105 * z + 1.05 * sin(.054 * x - .066 * z) + .048 * y)
    b = sin(.093 * x - .031 * z + .21 * y)
    return GREEN if a + .66 * b > -.09 else EARTH


def roundel(a, b, radius):
    r = hypot(a, b) / radius
    if r >= 1:
        return None
    angle = (atan2(a, b) + pi / 12) % (pi / 6) - pi / 12
    point = .86 / (cos(angle) + 3.05 * abs(sin(angle)))
    return IVORY if r < .43 or .48 < r < point else BLUE


def shark_mouth(x, y, z):
    """Red lips and alternating teeth follow one side projection onto both cheeks."""
    # Nose-art placement follows the AVG line-up photographed in NARA 535531.
    if z < -52.85 or z > -18.65:
        return None
    t = max(0., min(1., (z + 51.8) / 32.15))
    top = 29.92 + 1.58 * sin(pi * t) + 1.34 * t
    bottom = 20.02 - .35 * sin(pi * t) + 11.22 * t ** 2.05
    if z > -19.65:
        top, bottom = 31.25, 31.25
    rim = min(top - y, y - bottom)
    if rim < -.25 or (z > -19.65 and hypot(z + 19.65, y - 31.25) > .78):
        return None
    if rim < .15:
        return INK
    lip = .88 if y > (top + bottom) / 2 else 1.18
    if rim < lip:
        return RED
    # The first tooth on each side is partly lost into the inlet. Pattern phase
    # continues across the angled cheek panels, so all teeth keep their shape.
    f = (z + 51.3) / 3.76
    upper = max(0., 1 - abs(f % 1 - .53) / .45)
    lower = max(0., 1 - abs((f + .43) % 1 - .49) / .43)
    room = top - bottom
    if abs(x) >= 4.9 and (
        top - y < lip + upper * min(3.1, room * .43)
        or y - bottom < lip + lower * min(2.62, room * .38)
    ):
        return IVORY
    if z > -47.7 and z < -29 and y < bottom + lip + .85 + .55 * sin(pi * t):
        return (109, 35, 35)
    return INK


def shark_eye(y, z):
    # The black border is thick enough to keep the eye clear on the olive patches.
    a, b = z + 40.35, y - (34.95 + .20 * (z + 40.35))
    if (a / 5.2) ** 2 + (b / 2.04) ** 2 >= 1:
        return None
    if (a / 4.33) ** 2 + ((b + .08) / 1.37) ** 2 >= 1 or b > .92 - .067 * a:
        return INK
    pupil = hypot(a + 1.28, (b + .09) * 1.17)
    if pupil < .71:
        return INK
    if pupil < 1.16:
        return RED
    return IVORY


def skin_paint(sample):
    cube, face, (x, y, z) = sample.cube, sample.face, sample.point
    material = cube.material
    under = face == "down"
    span = abs(x)
    shade = 0
    if material == "nose":
        if (span > 6.25 or cube.name.startswith("intake_lip")) and face != "down":
            art = shark_eye(y, z) if span > 6.25 else None
            art = art or shark_mouth(x, y, z)
            if art:
                return art, 0
        under = y < 26.7 - .062 * (z + 33) + .38 * sin(.26 * z)
        if not under and span > 5.5 and -29.5 < z < -10 and 34.4 < y < 37.6:
            shade -= 7
        seams = (-47.0, -17.55)
    elif material == "skin":
        if face in ("west", "east") and span > 4.45:
            badge = roundel(z - 41.9, y - 23.7, 6.1)
            if badge:
                return badge, 0
        under = y < 23.45 - .143 * z + .57 * sin(.11 * z)
        seams = (28.8, 55.8, 69.15)
    elif material in ("wing", "control", "tailplane"):
        under = under or (face not in ("up", "down") and sample.v > .64)
        if material == "wing" and face in ("up", "down"):
            badge = roundel(span - 63.7, (z - 6.5) * (1 if face == "up" else -1), 9.85)
            if badge:
                return badge, 0
        if material == "wing":
            # Access panels and spar lines continue across the leading and trailing skins.
            if (abs(z - (-5.1 + .128 * span)) < .31 and 12 < span < 82
                    or abs(span - 40.7) < .4 and -9 < z < 24):
                shade -= 13
            if span < 19 and 4 < z < 27 and int((z + .3) * .84) % 3 != 0:
                shade -= 6
        seams = ()
    else:
        under = material == "underside"
        seams = ()

    color = GREY if under else camouflage(x, y, z)
    if any(abs(z - seam) < .29 for seam in seams):
        shade -= 14
    if face == "up":
        shade += 6
    if material in ("control", "tail_control"):
        shade -= 7
    return color, shade


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    shade = 0
    if material in ("skin", "nose", "wing", "tailplane", "control", "tail_control", "underside"):
        color, shade = skin_paint(sample)
    elif material in ("glass", "rear_glass"):
        color = GLASS
        if material == "rear_glass":
            # Glazed recesses on the sides of the rear turtledeck.
            if face not in ("east", "west") or not .12 < u < .83 or not .22 < v < .78:
                color = camouflage(x, y, z)
            else:
                shade -= 10
        else:
            if cube.name == "windscreen" and face != "down":
                framed = min(u, 1 - u) < .075 or abs(x) > 3.55 or min(v, 1 - v) < .09
            else:
                framed = (z < 1.68 or z > 13.15 or abs(z - 9.1) < .42
                          or face in ("east", "west") and y < 40.4 - .074 * z)
            if framed:
                color = (82, 88, 68)
            elif .32 < v + .34 * u < .58:
                shade += 19
            elif v > .62:
                shade -= 13
    elif material == "radiator":
        color = (43, 45, 40)
        p = (x + 7.58) % 5.05
        if .52 < p < 4.6 and 21 < y < 27.8:
            shade += 10 if int(y * 1.82) % 2 else 3
    else:
        color = COLORS[material]
        if material == "blade":
            r = hypot(x, y - PROP_HUB[1])
            if r > 24.23:
                color = (196, 154, 64)
            else:
                shade += 10 * (u < .19)
        elif material == "spinner":
            shade += 14 * (y > PROP_HUB[1] + 1.1)
        elif material == "rubber":
            if face in ("east", "west"):
                r = hypot(y - cube.pivot[1], z - cube.pivot[2])
                shade += 9 * (r < (.73 if "tail" in cube.name else 2.9))
            else:
                shade -= 5 * (int((y + z) * 1.4) % 3 == 0)
        elif material == "stack" and face == "south":
            shade -= 37

    # Fine texture only. Let the profile, glazing and paint carry the contrast.
    shade += rng.choice((-1, 0, 0, 0, 1))
    return tuple(max(0, min(255, channel + shade)) for channel in color)
