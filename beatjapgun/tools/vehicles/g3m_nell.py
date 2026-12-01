"""Mitsubishi G3M2 Model 21 in natural metal, parked on its three wheels."""

from math import atan2, cos, degrees, hypot, pi, tan


SPEC = {
    "zh_cn": "九六式陆上攻击机",
    "en_us": "G3M Nell",
    "preview_title": "Mitsubishi G3M Nell",
    "preview_subtitle": "G3M2 MODEL 21 / NATURAL METAL",
    "texture_size": 1024,
    "texels_per_unit": 1.35,
    "seed": 9621,
}

# 16 units per metre. Main-wheel contact midpoint is the origin.
# Overall dimensions from Meiji University Noborito Museum Bulletin 10, table 1.
HALF_SPAN = 200.0
NOSE = -83.2
TAIL = 180.0
ENGINE_X = 45.7
ENGINE_Y = 36.9
PROPELLER_Z = -40.5


def round_section(g, bone, name, center, axis, radius, depth, material, sides=8):
    """Crossed bars form a closed polygon with a small offset between end faces."""
    axial = "xyz".index(axis)
    wide, narrow = (axial + 1) % 3, (axial + 2) % 3
    for i in range(sides // 2):
        half = [0.0, 0.0, 0.0]
        half[axial] = depth / 2 - .013 * i
        half[wide] = radius
        half[narrow] = radius * tan(pi / sides)
        g.box(bone, f"{name}_{i}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=i * 360 / sides, pivot=center)


def fuselage_band(g, name, z0, z1, y, rx, ry, material="skin"):
    """Fit an eight-sided section to the station's elliptical cross section."""
    g.box("hull", f"{name}_deck", (-rx * .57, y - ry, z0),
          (rx * .57, y + ry, z1), material)
    g.box("hull", f"{name}_waist", (-rx, y - ry * .61, z0 + .02),
          (rx, y + ry * .61, z1 - .02), material)
    radius = hypot(rx, ry)
    reach = radius * .765
    depth = .235 * radius * min(rx / ry, ry / rx)
    angle = degrees(atan2(ry, rx))
    for i, sign in enumerate((-1, 1)):
        end_inset = .04 + i * .016
        g.box("hull", f"{name}_bevel_{i}",
              (-reach, y - depth, z0 + end_inset), (reach, y + depth, z1 - end_inset),
              material, axis="z", angle=sign * angle)


def pitched_box(g, name, half_width, front, rear, thickness, material, surface=0):
    """Roof or belly panel following two (Z, Y) profile points."""
    z = (front[0] + rear[0]) / 2
    y = (front[1] + rear[1]) / 2
    dz, dy = rear[0] - front[0], rear[1] - front[1]
    length = hypot(dz, dy)
    half_depth = thickness / 2
    # For the skin, the given line is the outer face of the plate.
    y -= surface * half_depth * dz / length
    z += surface * half_depth * dy / length
    g.box("hull", name, (-half_width, y - half_depth, z - length / 2),
          (half_width, y + half_depth, z + length / 2), material,
          axis="x", angle=-degrees(atan2(dy, dz)))


def fuselage(g):
    for name, z0, z1, y, rx, ry, material in (
        ("nose_tip", NOSE, -78.3, 44.6, 4.6, 4.0, "nose"),
        ("nose_bow", -80.0, -71.3, 44.45, 7.25, 6.2, "nose"),
        ("nose_flare", -73.2, -60.6, 43.8, 9.85, 8.1, "nose"),
        ("forebody", -62.0, -42.0, 43.4, 11.75, 10.3, "skin"),
        ("flight_deck", -44.3, -15.5, 41.5, 12.55, 11.55, "skin"),
        ("forward_cabin", -18.9, 18.5, 38.65, 12.85, 12.2, "skin"),
        ("wing_cabin", 14.0, 51.9, 34.7, 12.8, 12.05, "skin"),
        ("aft_cabin", 47.6, 82.2, 30.6, 11.7, 11.4, "skin"),
        ("rear_body", 76.5, 110.1, 26.5, 9.75, 9.7, "skin"),
        ("tail_body", 105.7, 137.5, 22.1, 7.5, 7.7, "skin"),
        ("tail_neck", 133.7, 158.2, 17.8, 5.25, 5.55, "skin"),
        ("tail_fairing", 154.9, 173.1, 15.0, 3.2, 3.35, "skin"),
        ("tail_cap", 170.5, TAIL, 13.65, 1.45, 1.1, "skin"),
    ):
        fuselage_band(g, name, z0, z1, y, rx, ry, material)

    # Long spine and keel soften the profile breaks between the cabin stations.
    pitched_box(g, "deck_spine", 6.0, (-19.0, 53.0), (80.7, 41.95), 6.25, "skin", surface=1)
    pitched_box(g, "tail_spine", 3.8, (80.1, 42.0), (158.3, 22.25), 6.1, "skin", surface=1)
    pitched_box(g, "tail_spine_cap", 1.22, (157.8, 22.4), (179.65, 14.78), 3.25, "skin", surface=1)
    pitched_box(g, "cabin_keel", 5.5, (-57.0, 33.2), (77.5, 18.9), 5.3, "skin", surface=-1)
    pitched_box(g, "tail_keel", 3.2, (76.7, 18.97), (158.0, 12.15), 4.0, "skin", surface=-1)
    g.box("hull", "windscreen_sill", (-9.15, 50, -59.0), (9.15, 53.02, -26.0), "skin")
    pitched_box(g, "sloped_windscreen", 8.2, (-60.2, 50.85), (-51.3, 56.69), 2.0, "canopy")
    fuselage_band(g, "cockpit", -52.3, -27.6, 53.66, 9.25, 5.3, "canopy")
    fuselage_band(g, "canopy_rear", -28.4, -17.0, 53.0, 7.7, 3.55, "canopy")
    pitched_box(g, "canopy_rear_fairing", 4.8, (-23, 55.9), (-12.8, 52.1), 1.5, "skin")

    # The closed, low dorsal observation hoods give the early model its profile.
    for name, y, z, radius, depth in (
        ("fore_observer", 50.2, 10.5, 4.5, 4.2),
        ("aft_observer", 43.2, 69.6, 5.5, 5.2),
    ):
        round_section(g, "hull", name, (0, y + .15, z), "y", radius, depth, "observer")
        g.box("hull", f"{name}_crown", (-radius * .64, y + depth / 2, z - radius * .64),
              (radius * .64, y + depth / 2 + 1.26, z + radius * .64), "observer",
              axis="y", angle=45)


def moving_pair(g, part, side, pivot):
    """Keep separate pivots on branches whose vehicle exporter permits singular names only."""
    name = f"{part}_{side}"
    try:
        g.bone(name, pivot, "hull")
    except ValueError as error:
        if str(error) != f"Invalid or duplicate bone: {name}":
            raise
        name = f"hatch_{name}"
        g.bone(name, pivot, "hull")
    return name


def lerp(first, last, t):
    return first + (last - first) * t


def wing_box(g, bone, name, sign, x0, x1, y0, y1, z0, z1, thickness, material):
    x, y = sign * (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    half_run = hypot(dx, dy) / 2
    g.box(bone, name, (x - half_run, y - thickness / 2, z0),
          (x + half_run, y + thickness / 2, z1), material,
          axis="z", angle=sign * degrees(atan2(dy, dx)))


# Span, leading edge, rear edge, centre height, and section depth.
WING = (
    (8.0, -17.7, 59.5, 35.6, 7.8),
    (44.0, -17.1, 52.8, 36.55, 7.6),
    (83.0, -13.7, 45.0, 39.80, 5.55),
    (150.0, -5.0, 28.5, 45.38, 3.45),
    (187.0, -.4, 20.3, 48.46, 2.07),
    (195.0, 1.4, 18.8, 49.09, 1.7),
    (198.2, 3.1, 16.0, 49.25, 1.43),
    (HALF_SPAN, 6.8, 11.7, 49.33, 1.12),
)


def wing(g, side, sign):
    bone = f"aileron_{side}"
    g.bone(bone, (sign * 144, 44.9, 22.76), "hull")
    for i, (first, last) in enumerate(zip(WING, WING[1:])):
        count = (2, 3, 6, 4, 2, 1, 1)[i]
        for j in range(count):
            a, b = j / count, (j + 1) / count
            mid = (a + b) / 2
            xa, xb = lerp(first[0], last[0], a), lerp(first[0], last[0], b)
            ya, yb = lerp(first[3], last[3], a), lerp(first[3], last[3], b)
            front, rear, depth = (lerp(first[k], last[k], mid) for k in (1, 2, 4))
            tag = f"{side}_wing_{i}_{j}"
            if i in (2, 3, 4):
                chord = lerp(10.4, 4.7, (lerp(first[0], last[0], mid) - 83) / 112)
                hinge = rear - chord
                wing_box(g, "hull", tag, sign, xa - .025, xb + .025, ya, yb,
                         front, hinge, depth, "wing")
                wing_box(g, bone, f"{tag}_aileron", sign, xa - .015, xb + .015,
                         ya - .22, yb - .22, hinge + .31, rear, depth * .83, "control")
            elif xb == HALF_SPAN:
                wing_box(g, "hull", tag, sign, xa - .024, xb, yb, yb,
                         front, rear, depth, "wing")
            else:
                wing_box(g, "hull", tag, sign, xa - .025, xb + .025, ya, yb,
                         front, rear, depth, "wing")


def engine(g, side, sign):
    x = sign * ENGINE_X
    prop_center = (x, ENGINE_Y, PROPELLER_Z)
    prop = moving_pair(g, "propeller", side, prop_center)
    for name, y, z, radius, depth, material, sides in (
        ("lip", ENGINE_Y, -35.2, 10.7, 3.6, "intake", 10),
        ("cowl", ENGINE_Y, -25.05, 11.5, 17.9, "cowl", 10),
        ("gear_bay", 34.1, -1.4, 10.45, 32.4, "skin", 8),
        ("long_fairing", 32.3, 17.75, 7.65, 18.2, "skin", 8),
        ("fairing_taper", 32.25, 31.1, 5.35, 16.0, "skin", 6),
    ):
        round_section(g, "hull", f"{side}_{name}", (x, y, z), "z", radius, depth,
                      material, sides)
    g.box("hull", f"{side}_exhaust", (x + sign * 8.55 - .86, 31.1, -20.4),
          (x + sign * 8.55 + .86, 33.5, -9.15), "exhaust", axis="x", angle=8)

    round_section(g, prop, f"{side}_hub", (x, ENGINE_Y, -39.65), "z", 3.2, 8.0, "hub", 6)
    for i in range(3):
        angle = (54 if sign < 0 else 63) + 120 * i
        for element, x0, x1, y0, y1, z0, z1 in (
            ("neck", -1.05, 1.25, 2.5, 10.15, -.40, .74),
            ("blade", -2.8, 2.25, 8.2, 23.8, -.54, .54),
            ("tip", -2.25, 1.58, 23.62, 25.5, -.39, .40),
        ):
            g.box(prop, f"{side}_prop_{i}_{element}", (x + x0, ENGINE_Y + y0, PROPELLER_Z + z0),
                  (x + x1, ENGINE_Y + y1, PROPELLER_Z + z1), "blade",
                  axis="z", angle=angle, pivot=prop_center)


def gear_strut(g, bone, name, x, a, b, width, material):
    """Fit a landing-gear member between two (Y, Z) points."""
    y, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dy, dz = b[0] - a[0], b[1] - a[1]
    half = width / 2
    run = hypot(dy, dz) / 2
    g.box(bone, name, (x - half, y - run, z - half), (x + half, y + run, z + half),
          material, axis="x", angle=degrees(atan2(dz, dy)))


def main_gear(g, side, sign):
    x, bone = sign * ENGINE_X, f"gear_{side}"
    g.bone(bone, (x, 29.2, -5.0), "hull")
    round_section(g, bone, f"{side}_tyre", (x, 8.4, 0), "x", 8.4, 4.7, "tyre")
    round_section(g, bone, f"{side}_axle", (x, 8.4, 0), "x", 3.32, 6.7, "hub", 6)
    for i, offset in enumerate((-2.72, 2.72)):
        gear_strut(g, bone, f"{side}_oleo_{i}", x + offset, (8.35, 0), (23.2, -2.7),
                   1.5, "strut")
        gear_strut(g, bone, f"{side}_sleeve_{i}", x + offset, (18.1, -1.77), (30.0, -4.4),
                   2.02, "skin")
        gear_strut(g, bone, f"{side}_brace_{i}", x + offset, (17.3, -1.5), (27.8, 15.15),
                   1.05, "strut")


def tailplane(g):
    g.bone("elevator", (0, 15.27, 166.6), "hull")
    spans = (
        (0.0, 13.0, 140.4, 177.65), (13.0, 27.0, 143.25, 178.85),
        (27.0, 42.5, 146.5, 176.75), (42.5, 54.5, 151.1, 174.65),
        (54.5, 60.6, 155.5, 171.2), (60.6, 62.5, 158.8, 166.55),
    )
    for side, sign in (("l", -1), ("r", 1)):
        for i, (xa, xb, front, back) in enumerate(spans):
            ya, yb = 15.05 + xa * .032, 15.05 + xb * .032
            join = 166.55
            depth = lerp(2.75, 1.08, xa / 62.5)
            wing_box(g, "hull", f"{side}_stabilizer_{i}", sign, xa, xb, ya, yb,
                     front, join, depth, "stabilizer")
            if back > join:
                wing_box(g, "elevator", f"{side}_elevator_{i}", sign, xa, xb, ya, yb,
                         join + .28, back, depth * .81, "control")
        fin(g, side, sign)


def fin_edge(g, bone, name, x, a, b, reach, thickness, material):
    """Extrude the sloping edge of a fin inward from a line in its YZ plane."""
    y, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dy, dz = b[0] - a[0], b[1] - a[1]
    run = hypot(dy, dz) / 2
    g.box(bone, name, (x - thickness / 2, y - run, z + min(0, reach)),
          (x + thickness / 2, y + run, z + max(0, reach)), material,
          axis="x", angle=degrees(atan2(dz, dy)), pivot=(x, y, z))


def fin(g, side, sign):
    x = sign * 31.0
    bone = moving_pair(g, "rudder", side, (x, 29.1, 165.65))
    fin_edge(g, "hull", f"{side}_fin_leading", x, (15.55, 142.4), (41.15, 152.95),
             8.7, 2.42, "fin")
    g.box("hull", f"{side}_fin_web", (x - 1.24, 15.48, 151.0),
          (x + 1.24, 37.8, 165.44), "fin")
    g.box("hull", f"{side}_fin_crown", (x - 1.10, 36.9, 152.7),
          (x + 1.10, 41.45, 165.44), "fin")
    g.box("hull", f"{side}_fin_top", (x - .88, 40.4, 155.5),
          (x + .88, 42.5, 165.44), "fin")
    fin_edge(g, bone, f"{side}_rudder_trailing", x, (15.6, 178.75), (39.25, 173.9),
             -6.32, 1.86, "rudder")
    g.box(bone, f"{side}_rudder_web", (x - .96, 15.52, 165.83),
          (x + .96, 39.85, 173.1), "rudder")
    g.box(bone, f"{side}_rudder_top", (x - .84, 38.1, 165.83),
          (x + .84, 41.93, 171.72), "rudder")


def build(g):
    g.bone("root")
    g.bone("hull")
    fuselage(g)
    for side, sign in (("l", -1), ("r", 1)):
        wing(g, side, sign)
        engine(g, side, sign)
        main_gear(g, side, sign)
    tailplane(g)
    g.bone("gear_tail", (0, 12.8, 151.2), "hull")
    gear_strut(g, "gear_tail", "tail_fork", 0, (3.15, 149.2), (13.35, 153.5),
               1.64, "strut")
    round_section(g, "gear_tail", "tail_tyre", (0, 3.15, 149.2), "x", 3.15, 2.05, "tyre")
    round_section(g, "gear_tail", "tail_axle", (0, 3.15, 149.2), "x", 1.17, 2.5, "hub")


METAL = (169, 174, 173)
PALETTE = {
    "wing": (177, 182, 179), "control": (159, 167, 162), "skin": METAL,
    "nose": METAL, "stabilizer": (175, 180, 177), "fin": (173, 178, 175),
    "rudder": (160, 169, 165), "cowl": (151, 162, 161), "intake": (160, 170, 167),
    "exhaust": (78, 69, 61), "hub": (189, 192, 179), "strut": (122, 134, 133),
    "tyre": (43, 49, 48), "blade": (63, 72, 72),
}
GLASS = (60, 92, 102)
FRAME = (157, 169, 164)
RED = (161, 48, 42)


def along(value, stations, width):
    return any(abs(value - station) < width for station in stations)


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    span = abs(x)
    material = cube.material
    tint = rng.randint(-1, 1)
    color = PALETTE.get(material, METAL)

    if material in ("wing", "control", "stabilizer"):
        tint += {"up": 5, "down": -15}.get(face, -7)
        if face in ("up", "down"):
            if material == "wing" and 25 < span < 185 and along(span, (61.4, 84.3, 122.4, 173.0), .45):
                tint -= 11
            if material == "control" and along(span, (117, 161, 182), .31):
                tint += 5
            if hypot(span - 136.0, z - 9.2) < 13.65:
                color, tint = RED, tint // 3
            elif material == "wing" and 13 < span < 41 and 17 < z < 31:
                tint -= 9
        if material == "wing" and span > 197.2 and 6.9 < z < 10.25:
            color = (139, 55, 47) if x < 0 else (58, 105, 89)
    elif material in ("skin", "nose", "fin", "rudder", "cowl", "intake"):
        tint += {"up": 9, "down": -16, "north": -5, "south": -9}.get(face, -2)
        if material == "skin" and face in ("east", "west", "up"):
            if along(z, (-51, -7, 28, 59, 92, 122, 145), .43):
                tint -= 13
            if span < 14 and 29 < z < 70 and 32.4 < y < 35.95 and face in ("east", "west"):
                if along(z, (34, 49.8, 66.6), 3.15):
                    color, tint = GLASS, tint - 7
        if material == "nose" and y > 41 and z < -75.1:
            color = GLASS
            if along(x, (0, -4.15, 4.15), .48) or along(y, (44.3,), .39):
                color = FRAME
            elif y > 45.7:
                tint += 15
        if material == "intake" and face == "north":
            dx, dy = span - ENGINE_X, y - ENGINE_Y
            radius = hypot(dx, dy)
            if radius < 8.55:
                color = (43, 50, 49)
                # Radial cylinders sit behind the round intake rim.
                tint += 27 * (3.15 < radius < 7.95 and cos(14 * atan2(dy, dx)) > .24)
            elif radius < 9.45:
                tint += 14
        if material == "cowl" and along(z, (-32.5, -18.5), .57):
            tint -= 16
        if material in ("fin", "rudder") and 31.4 < y < 32.15:
            tint -= 9
    elif material in ("canopy", "observer"):
        color = GLASS
        if material == "canopy":
            is_frame = (along(z, (-60, -52.4, -44.3, -34.0, -26.7, -18.5), .59)
                        or along(y, (51.4, 55.3), .34) or (face == "up" and span < .53))
        else:
            is_frame = along(x, (0,), .54) or along(z, (10.5, 69.6), .47)
        if is_frame:
            color = FRAME
        elif face == "up" or (material == "canopy" and y > 54.6):
            tint += 18
        else:
            tint -= 9
    elif material == "blade":
        radius = hypot(span - ENGINE_X, y - ENGINE_Y)
        if face == "north":
            color = (131, 141, 139)
        if 22.2 < radius < 24.2:
            color = RED
        elif sample.u < .16:
            tint += 14
    elif material == "tyre":
        radius = hypot(y - cube.pivot[1], z - cube.pivot[2])
        scale = 3.15 if cube.name.startswith("tail_") else 8.4
        if face in ("west", "east") and .57 < radius / scale < .72:
            tint += 7

    return tuple(round(channel + tint) for channel in color)
