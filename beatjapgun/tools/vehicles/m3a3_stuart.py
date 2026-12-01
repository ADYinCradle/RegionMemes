"""Chinese 1st Provisional Tank Group M3A3, Burma, 1944.

Dimensions follow the M3A3 data sheet (197.9 × 99.4 × 101 in, including
stowage box, side shields and MG mount). The glacis markings follow
The National WWII Museum photo 2012.127.139 (Billie R. Casey collection).
"""

from math import atan2, cos, degrees, hypot, radians, sin, sqrt


SPEC = {
    "zh_cn": "M3A3 斯图亚特轻型坦克",
    "en_us": "M3A3 Stuart",
    "preview_title": "M3A3 Stuart",
    "preview_subtitle": "1ST PROVISIONAL TANK GROUP / BURMA, 1944",
    "texture_size": 512,
    "texels_per_unit": 1.65,
    "seed": 33071944,
}

GLACIS_TOE = (-38.8, 17.0)  # Z, Y
GLACIS_CREST = (-26.7, 27.9)
REAR_CREST = (27.92, 27.9)
REAR_TOE = (35.85, 22.72)


def slope(g, bone, name, x0, x1, a, b, thickness, material):
    """Lay a plate between two longitudinal (Z, Y) stations."""
    dz, dy = b[0] - a[0], b[1] - a[1]
    z, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    half = hypot(dz, dy) / 2
    g.box(bone, name, (x0, y - thickness / 2, z - half),
          (x1, y + thickness / 2, z + half), material,
          axis="x", angle=-degrees(atan2(dy, dz)))


def drum(g, bone, name, center, radius, length, axis, material):
    """Use crossed bars for the silhouette of a shallow octagonal part."""
    normal = "xyz".index(axis)
    u, v = (normal + 1) % 3, (normal + 2) % 3
    for i, angle in enumerate((0, 45, 90, 135)):
        extent = [0.0] * 3
        extent[normal] = length / 2 - 0.012 * i
        extent[u] = radius
        extent[v] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i + 1}", tuple(c - e for c, e in zip(center, extent)),
              tuple(c + e for c, e in zip(center, extent)), material,
              axis=axis, angle=angle, pivot=center)


def track(g, side, x):
    bone = f"track_{side}"
    g.bone(bone, (x, 8.7, 0), "hull")
    # Small facets follow the drive sprocket and the low, trailing idler.
    # The straight runs share a continuous steel-shoe pattern in the atlas.
    outline = [
        (-21.0, .55), (27.6, .55), (30.2, 1.43), (32.55, 3.18),
        (33.85, 5.76), (33.73, 8.47), (32.26, 11.23), (29.7, 13.51),
        (23.25, 16.52), (-30.45, 16.95), (-33.43, 16.69), (-35.65, 15.3),
        (-37.01, 12.94), (-36.99, 10.29), (-35.62, 7.84), (-32.90, 5.8),
        (-25.64, 1.99), (-21.0, .55),
    ]
    for i, (a, b) in enumerate(zip(outline, outline[1:])):
        dz, dy = b[0] - a[0], b[1] - a[1]
        y, z = (a[1] + b[1]) / 2, (a[0] + b[0]) / 2
        half = hypot(dz, dy) / 2 + .16
        angle = -atan2(dy, dz)
        y = max(y, abs(half * sin(angle)) + .55 * cos(angle))
        g.box(bone, f"{bone}_run_{i + 1:02}", (x - 2.36, y - .55, z - half),
              (x + 2.36, y + .55, z + half), "track", axis="x", angle=degrees(angle))


def suspension(g, side, sign):
    x = 14.84 * sign
    track(g, side, x)

    for label, z, y, radius, material in (
        ("road_01", -20.0, 4.58, 4.08, "road"),
        ("road_02", -9.25, 4.58, 4.08, "road"),
        ("road_03", 4.9, 4.58, 4.08, "road"),
        ("road_04", 15.65, 4.58, 4.08, "road"),
        ("drive", -31.70, 11.43, 5.05, "drive"),
        ("idler", 27.42, 6.63, 6.14, "idler"),
        ("return_01", -17.60, 14.87, 1.62, "roller"),
        ("return_02", -.85, 14.75, 1.62, "roller"),
        ("return_03", 15.55, 14.63, 1.62, "roller"),
    ):
        bone = f"wheel_{side}_{label}"
        center = (x, y, z)
        g.bone(bone, center, "hull")
        drum(g, bone, bone, center, radius, 3.48, "x", material)

    def fitted(name, inner, outer, y0, y1, z0, z1, material="bogie", **rotation):
        x0, x1 = sorted((sign * inner, sign * outer))
        g.box("hull", f"{side}_{name}", (x0, y0, z0), (x1, y1, z1), material, **rotation)

    for index, z in enumerate((-14.625, 10.275), 1):
        fitted(f"bogie_{index}_tower", 12.0, 17.0, 9.70, 14.35, z - 1.77, z + 1.77)
        fitted(f"bogie_{index}_spring", 14.3, 16.55, 6.45, 10.65, z - 1.02, z + 1.02, "spring")
        fitted(f"bogie_{index}_saddle", 12.05, 17.36, 5.34, 7.53, z - 1.75, z + 1.75)
        for end, offset in (("front", -1), ("rear", 1)):
            station = z + 2.9 * offset
            fitted(f"bogie_{index}_arm_{end}", 15.58, 17.29, 4.60, 6.46,
                   station - 3.05, station + 3.05, axis="x", angle=-16 * offset)
            fitted(f"bogie_{index}_pin_{end}", 16.95, 17.52, 4.07, 5.20,
                   z + 5.375 * offset - .57, z + 5.375 * offset + .57, "pin",
                   axis="x", angle=45)
    fitted("idler_arm", 15.75, 17.26, 7.28, 9.15, 19.01, 28.1,
           axis="x", angle=20)
    fitted("idler_pin", 16.49, 17.7, 5.55, 7.71, 26.34, 28.50, "pin",
           axis="x", angle=45)


def plate_station(a, b, y):
    return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])


def upper_armor(g):
    # Keep the main plates and their markings continuous. Short edge strips
    # fit the taper where the glacis and rear meet the sloping hull sides.
    deck_edge = 14.72
    slope(g, "hull", "glacis", -deck_edge, deck_edge, GLACIS_TOE, GLACIS_CREST, .82, "glacis")
    slope(g, "hull", "rear_upper", -deck_edge, deck_edge, REAR_CREST, REAR_TOE, .82, "rear_bevel")
    stations = (17.0, 18.43, 19.86, 21.29, 22.72, 24.015, 25.31, 26.605, 27.9)
    for i, (ya, yb) in enumerate(zip(stations, stations[1:]), 1):
        xa, xb = (18.68 - (value - 17.0) * 3.96 / 10.9 for value in (ya, yb))
        y = (ya + yb) / 2
        reach = (xa + xb) / 2
        front = plate_station(GLACIS_TOE, GLACIS_CREST, y)
        rear = min(REAR_TOE[0], plate_station(REAR_CREST, REAR_TOE, y))
        half = hypot(yb - ya, xb - xa) / 2
        for side, sign in (("l", -1), ("r", 1)):
            left, right = sorted((sign * deck_edge, sign * reach))
            for name, a, b, material in (
                ("glacis_edge", GLACIS_TOE, GLACIS_CREST, "glacis"),
                ("rear_edge", REAR_CREST, REAR_TOE, "rear_bevel"),
            ):
                if name == "rear_edge" and ya < REAR_TOE[1]:
                    continue
                slope(g, "hull", f"{side}_{name}_{i}", left, right,
                      (plate_station(a, b, ya), ya), (plate_station(a, b, yb), yb),
                      .82, material)
            x = reach * sign
            g.box("hull", f"{side}_sloped_armor_{i}",
                  (x - .58, y - half, front), (x + .58, y + half, rear),
                  "side_armor", axis="z", angle=20 * sign)


def hull(g):
    g.box("hull", "lower_hull", (-12.35, 6.71, -33.7), (12.35, 17.6, 33.9), "underbody")
    g.box("hull", "upper_hull_core", (-14.55, 16.79, -26.50), (14.55, 27.78, 28.5), "armor")
    # Support the foot of the glacis beneath its visible surface.
    g.box("hull", "bow_core", (-14.9, 15.47, -38.04), (14.9, 17.65, -32.3), "armor")
    slope(g, "hull", "transmission_nose", -12.34, 12.34,
          (-39.13, 17.01), (-34.85, 6.90), 1.25, "cast")
    upper_armor(g)
    g.box("hull", "roof_plate", (-14.83, 27.25, -26.67), (14.83, 27.93, 27.98), "roof")
    g.box("hull", "rear_core", (-14.60, 16.78, 28.40), (14.60, 22.67, 35.52), "rear")
    g.box("hull", "rear_armor", (-14.70, 13.23, 33.0), (14.70, 22.74, 36.1), "rear")
    slope(g, "hull", "rear_lower", -12.32, 12.32,
          (33.28, 6.95), (35.69, 13.36), 1.00, "underbody")
    g.box("hull", "rear_stowage", (-10.1, 16.48, 35.85), (10.1, 22.10, 40.32), "stowage")
    g.box("hull", "rear_stowage_lid", (-10.35, 22.08, 35.83), (10.35, 22.59, 40.82), "fender")

    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((12.13 * sign, 20.20 * sign))
        g.box("hull", f"{side}_fender", (x0, 17.30, -33.33),
              (x1, 17.91, 31.13), "fender")
        slope(g, "hull", f"{side}_front_mudguard", x0 + .08, x1 - .08,
              (-39.35, 13.78), (-33.14, 17.62), .59, "fender")
        slope(g, "hull", f"{side}_rear_mudguard", x0 + .12, x1 - .12,
              (31.03, 17.58), (35.76, 14.43), .59, "fender")
        xa, xb = sorted((sign * 19.78, sign * 20.16))
        g.box("hull", f"{side}_fender_lower_lip", (xa, 16.77, -32.96),
              (xb, 17.38, 30.85), "fender_edge")
        suspension(g, side, sign)

        for label, z, direction in (("front", -38.93, -1), ("rear", 36.20, 1)):
            z0, z1 = sorted((z - .29 * direction, z + .62 * direction))
            cx = sign * 9.3
            y = 15.26 if label == "front" else 13.92
            g.box("hull", f"{side}_{label}_tow_lug", (cx - .94, y - .65, z0),
                  (cx + .94, y + .65, z1), "hardware")

        x = sign * 12.20
        drum(g, "hull", f"{side}_headlamp", (x, 20.32, -35.54),
             1.17, 1.16, "z", "headlamp" if side == "r" else "blackout")
        for edge in (-1, 1):
            a = x + 1.48 * edge
            g.box("hull", f"{side}_lamp_guard_{edge + 1}", (a - .19, 18.43, -36.37),
                  (a + .19, 22.32, -35.94), "hardware")
        g.box("hull", f"{side}_lamp_guard_bridge", (x - 1.67, 22.11, -36.37),
              (x + 1.67, 22.47, -35.94), "hardware")
        g.box("hull", f"{side}_lamp_guard_stay", (x - 1.66, 21.99, -36.14),
              (x + 1.66, 22.43, -32.64), "hardware", axis="x", angle=-23)

        hatch = "hatch_driver" if side == "l" else "hatch_bow_gunner"
        cx = sign * 7.20
        g.bone(hatch, (sign * 12.03, 28.26, -21.09), "hull")
        g.box(hatch, f"{side}_crew_hatch", (cx - 4.9, 27.93, -25.78),
              (cx + 4.9, 28.75, -16.71), "hatch")
        g.box(hatch, f"{side}_hull_periscope", (cx - 1.42, 28.72, -23.90),
              (cx + 1.42, 29.69, -21.94), "vision")

    drum(g, "hull", "bow_ball_mount", (7.51, 20.55, -35.41), 1.98, 1.75, "z", "cast")
    g.box("hull", "bow_port", (7.06, 20.11, -36.74), (7.98, 21.01, -36.24), "dark")
    g.box("hull", "travel_lock", (-1.11, 27.85, -26.59), (1.11, 29.02, -24.91), "hardware")
    g.bone("hatch_engine", (0, 28.0, 17.29), "hull")
    g.box("hatch_engine", "engine_access_panel", (-9.20, 27.93, 17.18),
          (9.20, 28.30, 27.24), "engine_deck")
    g.box("hull", "engine_vent", (-7.55, 23.23, 32.85),
          (7.55, 23.88, 36.04), "rear_vent", axis="x", angle=31.5)
    g.box("hull", "rear_exhaust", (-5.12, 13.14, 35.41),
          (5.12, 14.31, 36.74), "dark")


def turret(g):
    center = (0, 28.22, -2.55)
    g.bone("turret", center, "hull")
    drum(g, "turret", "seat_ring", center, 9.55, .86, "y", "ring")

    g.box("turret", "turret_core", (-7.45, 28.56, -14.84), (7.45, 37.52, 12.96), "armor")
    g.box("turret", "turret_waist", (-10.99, 28.56, -8.03), (10.99, 37.60, 10.85), "turret_side")
    g.box("turret", "radio_bustle", (-8.55, 29.06, 8.92), (8.55, 37.82, 17.29), "bustle")
    g.box("turret", "welded_front", (-7.22, 29.17, -15.21),
          (7.22, 37.08, -12.98), "armor", axis="x", angle=9)
    for side, sign in (("l", -1), ("r", 1)):
        for name, x, z, length, width, angle, bottom, top in (
            ("front_cheek", 7.35, -11.50, 8.0, 3.85, 30, 28.60, 37.58),
            ("bustle_corner", 8.6, 12.45, 7.89, 3.60, -34, 29.06, 37.79),
        ):
            x *= sign
            g.box("turret", f"{side}_{name}", (x - width / 2, bottom, z - length / 2),
                  (x + width / 2, top, z + length / 2), "bustle" if z > 0 else "turret_side",
                  axis="y", angle=angle * sign)
    g.box("turret", "bustle_access_plate", (-5.93, 30.42, 17.21),
          (5.93, 36.31, 17.62), "hatch")
    g.box("turret", "antenna_socket", (-7.27, 37.69, 14.32),
          (-5.74, 38.90, 15.84), "hardware")

    for label, x, z, hinge in (("commander", -4.35, .9, -1), ("gunner", 4.35, -1.55, 1)):
        bone = f"hatch_{label}"
        g.bone(bone, (x + 3.91 * hinge, 38.0, z), "turret")
        g.box(bone, f"{label}_cover", (x - 4.09, 37.59, z - 4.65),
              (x + 4.09, 38.37, z + 4.65), "hatch")
        g.box(bone, f"{label}_periscope", (x - 1.51, 38.33, z - 3.18),
              (x + 1.51, 39.42, z - 1.20), "vision")
    g.box("turret", "aa_pintle_base", (7.23, 37.82, 13.06), (8.30, 39.95, 14.36), "hardware")
    g.box("turret", "aa_pintle", (7.05, 39.83, 12.89), (8.50, 41.05, 14.55), "cast")

    g.bone("gun", (0, 30.89, -14.49), "turret")
    g.box("gun", "mantlet_shield", (-6.14, 28.96, -16.62), (6.14, 36.0, -14.13),
          "cast", axis="x", angle=5)
    drum(g, "gun", "mantlet_boss", (.19, 31.45, -16.57), 3.22, 2.10, "z", "cast")
    g.box("gun", "barrel_sleeve", (-1.24, 29.63, -21.20), (1.24, 32.15, -16.86), "cast")
    g.box("gun", "barrel_root", (-.84, 30.05, -27.0), (.84, 31.73, -19.40),
          "barrel", axis="z", angle=45)
    g.box("gun", "barrel", (-.63, 30.26, -39.58), (.63, 31.52, -26.81),
          "barrel", axis="z", angle=45)
    g.box("gun", "coax_aperture", (3.86, 31.90, -16.86), (4.93, 32.93, -15.88), "dark")


def build(g):
    g.bone("root")
    g.bone("hull")
    hull(g)
    turret(g)


PALETTE = {
    "armor": (103, 107, 73), "glacis": (110, 113, 77), "roof": (110, 113, 78),
    "side_armor": (101, 105, 71), "turret_side": (105, 109, 75), "bustle": (99, 103, 71),
    "rear": (86, 91, 63), "rear_bevel": (103, 107, 73),
    "underbody": (67, 74, 54), "cast": (93, 99, 68),
    "fender": (96, 99, 67), "fender_edge": (78, 83, 57),
    "hardware": (79, 87, 59), "hatch": (112, 115, 79), "stowage": (91, 96, 65),
    "engine_deck": (100, 104, 73), "rear_vent": (73, 79, 54), "ring": (60, 67, 47),
    "bogie": (88, 94, 65), "spring": (74, 81, 58), "pin": (101, 106, 73),
    "track": (62, 61, 53), "roller": (72, 77, 56), "barrel": (85, 93, 64),
    "headlamp": (69, 76, 54), "blackout": (62, 70, 50), "vision": (92, 99, 71),
    "dark": (44, 47, 38),
}


def glacis_mark(x, y, z):
    """White rectangle and hand-painted 7 on Casey's Burma photograph."""
    # Project onto the plane so the digit is proportioned along the slope.
    along = (y - 17.0 + (z + 38.8) * 1.11) / hypot(1, 1.11)
    if abs(x + .14) < 2.77 and 11.0 < along < 14.78:
        return True
    return (
        (7.72 < along < 8.72 and -1.08 < x < 1.60)
        or (5.02 < along <= 8.18 and abs(x - (1.03 + (along - 8.18) * .49)) < .54)
    )


def paint(sample, rng):
    cube, face, (x, y, z) = sample.cube, sample.face, sample.point
    u, v = sample.u, sample.v
    material = cube.material
    edge = min(u, v, 1 - u, 1 - v)
    shade = rng.randint(-2, 2)
    color = PALETTE.get(material, (100, 104, 73))

    if material in ("road", "drive", "idler"):
        dy, dz = y - cube.pivot[1], z - cube.pivot[2]
        radius = {"road": 4.08, "drive": 5.05, "idler": 6.14}[material]
        r = hypot(dy, dz) / radius
        theta = atan2(dy, dz)
        steel = (108, 112, 77) if material == "drive" else (101, 106, 74)
        if r < .26:
            color = (112, 115, 82)
        elif r < .75 and material != "drive":
            spokes = 5 if material == "road" else 6
            color = steel if cos(spokes * theta) > .13 else (61, 67, 48)
        elif r < .86 or material == "drive":
            color = steel
            if material == "drive":
                shade -= 24 * (.38 < r < .76 and cos(8 * theta) < .46)
                shade += 10 * (r > .82 and cos(14 * theta) > .4)
        else:
            color = (55, 58, 48) if material == "road" else (78, 83, 60)
    elif material == "track":
        a = radians(cube.angle)
        along = z + (z - cube.pivot[2]) * (cos(a) - 1) - (y - cube.pivot[1]) * sin(a)
        shoe = (along / 2.24) % 1
        lip = abs(x - cube.pivot[0]) > 1.79
        shade += 15 if lip else 5
        shade -= 21 * (shoe < .22)
        shade += 12 * (lip and .30 < shoe < .68)
    elif material in ("side_armor", "glacis"):
        shade += 4 if y > 24 else -2
        if material == "glacis" and face == "up" and glacis_mark(x, y, z):
            color = (221, 217, 196)
        elif material == "side_armor":
            front = GLACIS_TOE[0] + (y - GLACIS_TOE[1]) * 1.11
            shade += 11 * (z - front < .83 or y > 27.43)
    elif material in ("turret_side", "bustle", "roof", "armor", "fender"):
        shade += 7 * (edge < .045) - 5 * (face not in ("up", "down") and v > .88)
        if material == "roof" and face == "up":
            shade -= 14 * (abs(z - 16.6) < .35 or abs(z - 27.13) < .34)
    elif material in ("engine_deck", "rear_vent") and face == "up":
        if abs(x) > 1.30 and edge > .09:
            shade += 6 if int(z * 1.32) % 2 else -27
    elif material == "hatch":
        shade += 9 * (edge < .095) - 11 * (.095 <= edge < .17)
    elif material == "vision":
        if face == "north" and .12 < u < .88:
            color = (46, 56, 49) if v > .4 else (121, 128, 93)
    elif material in ("headlamp", "blackout") and face == "north":
        r = hypot(x - cube.pivot[0], y - cube.pivot[1])
        if r < .85:
            color = (196, 194, 149) if material == "headlamp" else (107, 110, 79)
            shade -= 37 * (material == "blackout" and v < .53)
    elif material == "barrel" and face == "north":
        color = (37, 42, 33) if hypot(u - .5, v - .5) < .40 else (109, 112, 78)
    elif material == "spring":
        shade -= 17 * (int(y * 1.8) % 2 == 0)
    elif material == "bogie":
        shade += 10 * (edge < .105)
    elif material == "cast":
        shade -= 7 * (v > .72)

    if material in ("fender", "hatch", "cast") and edge < .12 and rng.randrange(37) == 0:
        shade += 12
    return tuple(max(0, min(255, channel + shade)) for channel in color)

