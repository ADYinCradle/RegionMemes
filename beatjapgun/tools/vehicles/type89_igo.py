"""Type 89 I-Go Otsu, closed hatches, at 16 model units per metre."""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tan

SPEC = {
    "zh_cn": "八九式中战车",
    "en_us": "Type 89 I-Go",
    "preview_title": "Type 89 I-Go",
    "preview_subtitle": "OTSU / 57 MM SHORT BARREL",
    "texture_size": 512,
    "texels_per_unit": 1.65,
    "seed": 890057,
}

# The overall 5.75 x 2.18 x 2.56 m envelope includes the trench tail and cupola.
# Dimensions: https://combat1.tank.jp/89SHIK-O.htm
# Exterior: https://aobamil.sakura.ne.jp/Photo/89TK/89TK.html
TRACK_X = 14.88
HALF_TREAD = 2.56
TRACK_PATH = (
    (-33.0, .62), (22.6, .62), (27.5, 2.1), (30.4, 5.3),
    (31.4, 9.1), (30.2, 12.9), (27.0, 15.8), (23.0, 16.8),
    (-31.4, 19.2), (-36.8, 20.0), (-40.6, 18.8), (-43.25, 16.0),
    (-44.3, 12.45), (-43.0, 8.8), (-38.6, 3.5), (-33.0, .62),
)


def octagon(g, bone, name, center, radius, depth, material, axis):
    """A regular octagonal profile formed by four crossing strips."""
    axial = "xyz".index(axis)
    across, narrow = (axial + 1) % 3, (axial + 2) % 3
    for index, angle in enumerate((0, 45, 90, 135)):
        half = [0.0, 0.0, 0.0]
        half[axial] = depth / 2 - .014 * index
        half[across] = radius
        half[narrow] = radius * (sqrt(2) - 1)
        start = tuple(value - extent for value, extent in zip(center, half))
        end = tuple(value + extent for value, extent in zip(center, half))
        g.box(bone, f"{name}_{index + 1}", start, end, material,
              axis=axis, angle=angle, pivot=center)


def plate(g, bone, name, x0, x1, start, end, thickness, material, overlap=0):
    """Place a straight sheet between two (Z, Y) stations."""
    za, ya = start
    zb, yb = end
    y, z = (ya + yb) / 2, (za + zb) / 2
    half = hypot(zb - za, yb - ya) / 2 + overlap
    g.box(bone, name, (x0, y - thickness / 2, z - half),
          (x1, y + thickness / 2, z + half), material,
          axis="x", angle=degrees(atan2(ya - yb, zb - za)))


def running_gear(g, side, sign):
    x = sign * TRACK_X
    bone = f"track_{side}"
    g.bone(bone, (x, 9.1, -5.5), "hull")
    for index, (start, end) in enumerate(zip(TRACK_PATH, TRACK_PATH[1:])):
        # Keep the long ground run at Y=0. The angled links overlap at their ends.
        inset = .012 * (index % 2)
        thickness = 1.24 if index == 0 else 1.16
        plate(g, bone, f"{bone}_run_{index:02}", x - HALF_TREAD + inset,
              x + HALF_TREAD - inset, start, end, thickness, "track", .33)

    # The skirt masks the upper halves of the nine small road wheels.
    road_stations = (-33.15, -24.05, -17.94, -11.83, -5.72, .39, 6.5, 12.61, 18.72)
    for index, z in enumerate(road_stations, 1):
        name = f"wheel_{side}_road_{index:02}"
        center = (x, 4.45 if index == 1 else 3.96, z)
        g.bone(name, center, "hull")
        octagon(g, name, name, center, 2.77, 3.62, "road_wheel", "x")

    for index, (z, y) in enumerate(((-23.6, 17.25), (-10.9, 16.69),
                                    (1.9, 16.13), (14.8, 15.55)), 1):
        name = f"wheel_{side}_return_{index:02}"
        center = (x, y, z)
        g.bone(name, center, "hull")
        inner, outer = sorted((sign * 12.55, x + sign * 1.31))
        g.box(name, f"{name}_axle", (inner, y - .56, z - .56),
              (outer, y + .56, z + .56), "steel")
        octagon(g, name, name, center, 1.16, 2.12, "hub", "x")

    for label, y, z, radius in (("idler", 12.95, -37.85, 6.13),
                                 ("drive", 9.2, 24.4, 5.83)):
        name = f"wheel_{side}_{label}"
        center = (x, y, z)
        g.bone(name, center, "hull")
        octagon(g, name, name, center, radius, 3.67, label, "x")
        octagon(g, name, f"{name}_hub", (x + sign * 1.82, y, z),
                radius * .26, .62, "hub", "x")


def chassis(g):
    hull = "hull"

    def box(name, start, end, material="armor"):
        g.box(hull, name, start, end, material)

    box("belly", (-12.6, 6.8, -31.1), (12.6, 20.6, 22.2), "underbody")
    box("fighting_box", (-12.8, 17.0, -26.08), (12.8, 28.95, 2.75))
    box("rear_plate", (-12.65, 11.0, 2.65), (12.65, 23.65, 27.6))
    plate(g, hull, "rear_roof_slope", -12.72, 12.72, (1.78, 26.59), (12.6, 23.17), 4.96, "armor")
    plate(g, hull, "engine_deck", -12.72, 12.72, (13.08, 24.47), (27.66, 22.78), 2.15, "armor")
    plate(g, hull, "lower_stern", -12.62, 12.62, (21.55, 7.02), (27.35, 11.6), .68, "underbody")
    plate(g, hull, "bow_floor", -12.64, 12.64, (-36.32, 11.55), (-30.55, 6.99), .8, "underbody")
    # The thick solid bow keeps the steep front face attached to the hull sides.
    plate(g, hull, "glacis", -12.9, 12.9, (-33.06, 9.62), (-22.74, 27.02), 8.5, "glacis")

    for side, sign in (("l", -1), ("r", 1)):
        def side_box(name, inner, outer, y0, y1, z0, z1, material="armor", **rotation):
            x0, x1 = sorted((sign * inner, sign * outer))
            g.box(hull, f"{side}_{name}", (x0, y0, z0), (x1, y1, z1), material, **rotation)

        side_box("skirt", 16.15, 17.18, 5.16, 10.38, -30.45, 21.65, "skirt")
        side_box("skirt_sloping_flange", 12.98, 17.64, 11.34, 12.05, -30.51, 21.45,
                 "skirt_flange", axis="z", angle=-34 * sign)
        xa, xb = sorted((16.15 * sign, 17.16 * sign))
        plate(g, hull, f"{side}_skirt_nose", xa, xb, (-41.2, 11.76), (-32.34, 10.3),
              6.27, "skirt_end")
        plate(g, hull, f"{side}_skirt_transition", xa, xb, (-34.2, 9.85), (-29.75, 7.68),
              5.2, "skirt_end", .38)
        plate(g, hull, f"{side}_skirt_rear", xa, xb, (20.7, 7.55), (27.53, 8.98),
              4.85, "skirt_end", .32)
        side_box("leading_arm", 12.44, 16.06, 7.64, 12.43, -35.7, -28.9, "underbody")
        xmin, xmax = sorted((12.45 * sign, 17.36 * sign))
        plate(g, hull, f"{side}_mudguard", xmin, xmax, (-32.9, 22.0), (26.2, 20.17), .58, "armor")
        plate(g, hull, f"{side}_mudguard_tip", xmin, xmax, (-40.0, 21.27), (-32.7, 22.0),
              .58, "armor")
        side_box("mudguard_bracket", 12.25, 14.45, 21.47, 23.55, -34.25, -32.55)
        side_box("tow_lug", 8.5, 10.5, 11.95, 13.7, -37.0, -34.85, "steel")
        running_gear(g, side, sign)

    # The driver's visor sits on the crew's right; the one-piece hatch is below the bow MG.
    plate(g, hull, "driver_window", 3.18, 11.42, (-29.21, 24.37), (-27.19, 27.77), .83, "armor")
    plate(g, hull, "driver_slit", 4.08, 10.46, (-28.9, 25.63), (-28.53, 26.25), .39, "slit")
    box("driver_side_visor", (12.69, 25.66, -25.5), (13.13, 27.73, -21.53), "visor")
    octagon(g, hull, "bow_mg_mount", (-8.23, 25.98, -28.53), 2.4, 1.9, "armor", "z")
    octagon(g, hull, "bow_mg", (-8.23, 25.98, -30.30), .76, 2.43, "pipe", "z")
    plate(g, hull, "lamp_cover", -1.48, 1.48, (-30.6, 22.03), (-29.44, 23.99), .62, "lamp")

    g.bone("hatch_bow", (-11.36, 17.94, -33.0), hull)
    plate(g, "hatch_bow", "bow_access_panel", -11.42, -3.5, (-35.97, 13.0),
          (-30.17, 22.78), .46, "panel")
    for index, (z, y) in enumerate(((-35.39, 14.65), (-33.60, 17.67), (-31.81, 20.68)), 1):
        plate(g, "hatch_bow", f"bow_hinge_{index}", -12.0, -10.38,
              (z - .22, y - .37), (z + .22, y + .37), .44, "steel")

    g.bone("hatch_engine", (0, 25.2, 16.13), hull)
    plate(g, "hatch_engine", "engine_cover", -8.7, 8.7, (16.16, 25.21),
          (21.22, 24.63), .49, "panel")
    plate(g, hull, "deck_intake", -9.3, 9.3, (21.98, 24.6), (26.9, 24.01), .51, "grille")
    box("muffler_guard", (-15.62, 21.23, 12.3), (-12.44, 24.52, 25.6), "grille")
    box("exhaust_tip", (-14.84, 21.86, 25.22), (-13.48, 23.29, 27.38), "pipe")

    # The spade's shallow upturned sled and its two braces are fixed to the stern.
    plate(g, hull, "tail_skid_low", -10.75, 10.75, (26.70, 10.3), (35.4, 9.1), .95, "skid", .12)
    plate(g, hull, "tail_skid_ramp", -10.75, 10.75, (35.2, 9.12), (46.85, 15.4), .98, "skid")
    for side, x in (("l", -10.05), ("r", 10.05)):
        plate(g, hull, f"tail_brace_{side}", x - .69, x + .69,
              (26.9, 20.3), (43.6, 14.2), 1.42, "armor")


def turret(g):
    ring = (-1.1, 29.22, -10.6)
    g.bone("turret", ring, "hull")
    octagon(g, "turret", "ring", ring, 8.53, .86, "steel", "y")
    for name, y, radius, depth in (("lower", 30.65, 11.03, 2.36),
                                   ("middle", 33.79, 10.74, 4.1),
                                   ("shoulder", 36.52, 10.46, 1.62)):
        octagon(g, "turret", f"wall_{name}", (-1.1, y, -10.6), radius, depth, "turret_wall", "y")
    octagon(g, "turret", "turret_roof", (-1.1, 37.43, -10.6), 10.15, .61, "armor", "y")
    octagon(g, "turret", "rear_mg_socket", (-7.48, 33.61, -.78), 2.05, 1.87, "armor", "z")
    octagon(g, "turret", "rear_mg", (-7.48, 33.61, .76), .7, 3.13, "pipe", "z")
    g.box("turret", "gunner_sight", (-8.7, 33.84, -20.31), (-6.16, 35.16, -19.6), "visor")

    octagon(g, "turret", "cupola", (2.57, 38.96, -5.84), 4.35, 2.53, "cupola", "y")
    g.bone("hatch_commander", (2.57, 40.12, -1.7), "turret")
    octagon(g, "hatch_commander", "cupola_lid", (2.57, 40.50, -5.84), 4.68, .92, "lid", "y")
    g.bone("hatch_loader", (-6.72, 37.77, -7.56), "turret")
    g.box("hatch_loader", "loader_lid", (-8.28, 37.64, -14.0), (-3.12, 38.12, -7.44), "panel")

    trunnion = (-.79, 33.71, -20.56)
    g.bone("gun", trunnion, "turret")
    g.box("gun", "mantlet", (-4.4, 30.54, -23.29), (2.85, 35.8, -20.05), "mantlet")
    octagon(g, "gun", "root_collar", (-.79, 33.71, -23.32), 1.64, 1.62, "steel", "z")
    octagon(g, "gun", "short_barrel", (-.79, 33.71, -26.62), 1.09, 6.54, "pipe", "z")
    octagon(g, "gun", "muzzle", (-.79, 33.71, -30.05), 1.17, .69, "muzzle", "z")
    octagon(g, "gun", "lower_sleeve", (-.79, 31.83, -25.0), .88, 3.89, "steel", "z")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    turret(g)


CAMOUFLAGE = {
    "khaki": (148, 126, 81),
    "olive": (86, 96, 65),
    "earth": (115, 80, 58),
    "ochre": (188, 151, 76),
}
ARMOR_TONE = {
    "armor": 0, "glacis": 2, "panel": 3, "underbody": -24, "skirt": -9,
    "skirt_end": -9, "skirt_flange": -9, "skid": -13, "turret_wall": 0, "cupola": 1, "lid": 1,
    "visor": 1, "mantlet": -2, "lamp": 0,
}
METAL = {
    "steel": (82, 77, 58), "hub": (108, 98, 72), "pipe": (73, 68, 57),
    "muzzle": (91, 84, 70), "slit": (44, 42, 33), "grille": (94, 88, 66),
}


def camouflage(x, y, z):
    # The irregular fields and thin ochre bands continue across the armor joints.
    field = (sin(.107 * z + .17 * y + .58 * cos(.21 * x))
             + .75 * sin(.20 * x - .106 * z + .08 * y)
             + .32 * cos(.15 * z + .27 * x - .12 * y))
    crossing = -6 + .74 * x + 4.7 * sin(.17 * x + .072 * y) + .31 * (y - 20)
    lengthwise = -2.6 + 6.0 * sin(.12 * z + .08 * y) + .23 * (y - 20)
    if abs(z - crossing) < 1.20 or abs(x - lengthwise) < .91:
        return CAMOUFLAGE["ochre"]
    if field > .38:
        return CAMOUFLAGE["olive"]
    if field < -.47:
        return CAMOUFLAGE["earth"]
    return CAMOUFLAGE["khaki"]


def armor_details(sample):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    u, v = sample.u, sample.v
    material = cube.material
    tone = ARMOR_TONE[material]
    if face not in ("up", "down"):
        tone += -5 if v > .74 else 1
    if material == "skirt" and face in ("east", "west"):
        # The joints and rivet rows live on one broad side armor plate.
        if min(abs(z + 15.1), abs(z - 3.4)) < .42:
            tone -= 26
        if (abs(y - 9.56) < .37 or abs(y - 5.94) < .37) and (z + 32) % 3.25 < .65:
            tone += 22
    elif material == "turret_wall" and face not in ("up", "down"):
        radius = hypot(x + 1.1, z + 10.6)
        at_edge = radius > 9.9 and (abs(y - 30.36) < .39 or abs(y - 36.32) < .38)
        if at_edge and (atan2(z + 10.6, x + 1.1) * 10) % 2.8 < .72:
            tone += 16
    elif material == "cupola" and face not in ("up", "down"):
        if 39.02 < y < 39.62 and .31 < u < .69:
            tone -= 51
    elif material in ("panel", "lid") and face in ("up", "south"):
        if min(u, v, 1 - u, 1 - v) < .055:
            tone -= 17
    elif material == "visor" and face not in ("up", "down"):
        if .17 < u < .83 and .36 < v < .57:
            tone -= 50
    elif material == "mantlet" and face == "north":
        if .13 < u < .84 and .15 < v < .80:
            tone -= 18
    return tone


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    u, v = sample.u, sample.v
    material = cube.material
    tone = 0
    if material in ARMOR_TONE:
        color = camouflage(x, y, z)
        tone += armor_details(sample)
        if material == "glacis" and face == "up":
            # Small army star on the bow. Unit markings are left unspecified.
            sx, sy = x + .08, (.90 - v) * 20.23
            angle = (atan2(sx, sy) + pi / 5) % (2 * pi / 5) - pi / 5
            tip = 1.38 / (cos(angle) + tan(2 * pi / 5) * abs(sin(angle)))
            if hypot(sx, sy) < tip:
                color = (223, 184, 101)
        if material == "lamp" and face == "up" and hypot(u - .5, v - .46) < .27:
            color = (157, 147, 108)
    elif material == "track":
        color = (76, 72, 62)
        length = cube.end[2] - cube.start[2]
        along = v if face in ("up", "down") else u
        pitch = (along * max(1, round(length / 2.25))) % 1
        tone += 16 if .27 < pitch < .75 else -12
        if face in ("up", "down") and (.12 < u < .17 or .83 < u < .88):
            tone += 10
    elif material in ("road_wheel", "idler", "drive"):
        _, py, pz = cube.pivot
        radius = (cube.end[1] - cube.start[1]) / 2
        r = hypot(y - py, z - pz) / radius
        color = (100, 92, 66) if r < .82 else (62, 59, 51)
        if material != "road_wheel" and face in ("east", "west"):
            if .34 < r < .73 and cos(8 * atan2(y - py, z - pz)) < .28:
                tone -= 25
    else:
        color = METAL[material]
        if material == "grille" and face in ("up", "east", "west"):
            tone -= 36 if int(z * 1.9) % 3 else 0
        elif material in ("pipe", "muzzle") and face in ("north", "south"):
            cx, cy, _ = cube.pivot
            radius = .52 if material == "muzzle" else .29
            if hypot(x - cx, y - cy) < radius:
                color = (34, 32, 27)

    # Faint variation keeps large plates flat, with sparse abrasion at exposed edges.
    tone += rng.randint(-1, 1)
    if min(u, v, 1 - u, 1 - v) < .045 and rng.random() < .085:
        tone += 8
    return tuple(max(0, min(255, channel + tone)) for channel in color)
