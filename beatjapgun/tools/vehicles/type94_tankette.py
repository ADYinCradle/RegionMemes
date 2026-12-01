"""Early Type 94 with the raised rear idler and a single rear machine-gun turret."""

from math import atan2, cos, degrees, hypot, pi, sin, tan

SPEC = {
    "zh_cn": "九四式轻装甲车",
    "en_us": "Type 94 Tankette",
    "preview_subtitle": "EARLY PRODUCTION / RAISED REAR IDLER",
    "texture_size": 512,
    "texels_per_unit": 2.0,
    "seed": 940193,
}

# combat1.tank.jp/94SHIKI.htm: 3.08 m long, 1.62 m wide and 1.62 m high.
# Model units: 16 per metre. +X is the driver's right, and -Z is forward.
TRACK_X = 11.46
TRACK_HALF_WIDTH = 1.33
TREAD_HALF_DEPTH = .39
TRACK_PATH = (
    (-14.10, .39), (13.58, .39), (20.00, 6.15), (21.47, 7.35),
    (22.34, 9.30), (21.87, 11.05), (20.23, 12.40), (-17.90, 14.10),
    (-20.57, 13.83), (-22.70, 12.21), (-23.32, 9.91),
    (-22.29, 7.34), (-19.34, 4.83), (-14.10, .39),
)
SIDE_FACES = ("east", "west", "north", "south")


def centered_box(g, bone, name, center, half, material, **rotation):
    start = tuple(c - h for c, h in zip(center, half))
    end = tuple(c + h for c, h in zip(center, half))
    g.box(bone, name, start, end, material, **rotation)


def faceted_disc(g, bone, name, center, radius, depth, material, axis, facets=8):
    """Crossed bars give the round pieces a clean silhouette in the cuboid format."""
    ai = "xyz".index(axis)
    u, v = (ai + 1) % 3, (ai + 2) % 3
    for i in range(facets // 2):
        half = [0.0, 0.0, 0.0]
        half[ai] = depth / 2 - .012 * i  # Keep the shared end faces apart.
        half[u] = radius
        half[v] = radius * tan(pi / facets)
        centered_box(g, bone, f"{name}_{i + 1}", center, half, material,
                     axis=axis, angle=360 * i / facets, pivot=center)


def slope(g, bone, name, x0, x1, a, b, thickness, material):
    """Place a plate between two (Z, Y) stations."""
    za, ya = a
    zb, yb = b
    angle = -degrees(atan2(yb - ya, zb - za))
    centered_box(g, bone, name, ((x0 + x1) / 2, (ya + yb) / 2, (za + zb) / 2),
                 ((x1 - x0) / 2, thickness / 2, hypot(zb - za, yb - ya) / 2),
                 material, axis="x", angle=angle)


def tracks(g, side, x):
    bone = f"track_{side}"
    g.bone(bone, (x, 0, 0), "hull")
    for i, ((za, ya), (zb, yb)) in enumerate(zip(TRACK_PATH, TRACK_PATH[1:])):
        angle = -degrees(atan2(yb - ya, zb - za))
        half_run = hypot(zb - za, yb - ya) / 2
        # The texture carries the shoe joints along each flat run.
        push = .16
        if i == 0:
            push = .08
        elif i in (1, len(TRACK_PATH) - 2):
            push = .11
        half_width = TRACK_HALF_WIDTH - .004 * i  # Prevent coplanar faces at the joints.
        centered_box(g, bone, f"{bone}_{i:02}", (x, (ya + yb) / 2, (za + zb) / 2),
                     (half_width, TREAD_HALF_DEPTH, half_run + push), "track",
                     axis="x", angle=angle)


def wheel(g, side, name, center, radius, width, material):
    bone = f"wheel_{side}_{name}"
    g.bone(bone, center, "hull")
    x, y, z = center
    x0, x1 = sorted((x, 9.05 if x > 0 else -9.05))
    g.box(bone, f"{bone}_axle", (x0, y - .41, z - .41), (x1, y + .41, z + .41), "fitting")
    faceted_disc(g, bone, bone, center, radius, width, material, "x")


def running_gear(g):
    for side, sign in (("l", -1), ("r", 1)):
        x = TRACK_X * sign
        tracks(g, side, x)
        for i, z in enumerate((-13.65, -6.84, 6.12, 12.93), 1):
            wheel(g, side, f"road_{i:02}", (x, 3.86, z), 3.10, 2.18, "road")
        wheel(g, side, "drive", (x, 10.19, -18.92), 3.61, 2.17, "sprocket")
        wheel(g, side, "idler", (x, 9.43, 19.01), 2.64, 2.12, "idler")
        for i, (y, z) in enumerate(((11.40, -8.07), (10.76, 8.75)), 1):
            wheel(g, side, f"return_{i:02}", (x, y, z), 1.79, 1.79, "idler")

        x0, x1 = sorted((sign * 8.73, sign * 10.65))
        centered_box(g, "hull", f"{side}_spring_cover", (sign * 9.78, 8.38, -.42),
                     (1.38, 1.05, 7.42), "suspension")
        for i, (a, b) in enumerate(((-12.2, -7.7), (11.75, 7.11)), 1):
            slope(g, "hull", f"{side}_spring_arm_{i}", x0, x1,
                  (a, 5.10), (b, 8.18), 1.70, "suspension")
        for i, z in enumerate((-10.24, 9.53), 1):
            centered_box(g, "hull", f"{side}_bogie_{i}", (sign * 9.9, 4.85, z),
                         (1.04, .79, 4.00), "suspension")


def chassis(g):
    hull = "hull"
    g.box(hull, "tub", (-9.42, 4.65, -19.45), (9.42, 12.10, 22.36), "lower")
    g.box(hull, "nose_plate", (-9.97, 8.75, -24.64), (9.97, 11.80, -21.32), "armor")
    slope(g, hull, "lower_bow", -9.55, 9.55, (-24.21, 9.12), (-18.65, 4.95),
          .87, "lower")
    slope(g, hull, "glacis", -10.2, 10.2, (-24.47, 11.54), (-9.48, 15.24),
          1.04, "armor")
    g.box(hull, "crew_shell", (-9.89, 11.12, -9.59), (9.89, 17.29, 22.43), "armor")
    g.box(hull, "rear_plate", (-9.58, 8.60, 22.22), (9.58, 16.05, 24.10), "armor")
    slope(g, hull, "rear_shoulder", -9.85, 9.85, (21.80, 17.12), (24.00, 15.81),
          .66, "armor")
    slope(g, hull, "rear_belly", -9.45, 9.45, (21.69, 4.99), (23.93, 9.10),
          .62, "lower")

    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((sign * 9.31, sign * 12.96))
        g.box(hull, f"{side}_fender", (x0, 14.15, -20.85), (x1, 14.77, 19.18), "fender")
        slope(g, hull, f"{side}_fender_bow", x0, x1, (-24.40, 13.08), (-20.55, 14.45),
              .56, "fender")
        slope(g, hull, f"{side}_fender_tail", x0, x1, (18.94, 14.47), (22.93, 12.77),
              .56, "fender")
        centered_box(g, hull, f"{side}_tow_lug", (sign * 6.34, 8.40, -23.98),
                     (.69, .50, .57), "fitting")

    # Engine access sits low on the left. The raised right blister carries the driver's visor.
    slope(g, hull, "engine_grille", -8.83, -1.05, (-16.80, 14.10), (-9.65, 15.86),
          .48, "grille")
    slope(g, hull, "driver_cowl", .79, 9.90, (-11.26, 14.72), (-8.92, 18.19),
          2.15, "armor")
    g.box(hull, "driver_blister", (.78, 15.13, -9.71), (9.89, 18.61, -2.66), "armor")
    g.bone("hatch_driver", (5.4, 18.28, -9.93), hull)
    slope(g, "hatch_driver", "driver_visor", 2.38, 8.61, (-11.13, 16.48), (-10.00, 18.23),
          .53, "visor")
    g.bone("hatch_driver_roof", (5.33, 18.69, -3.28), hull)
    g.box("hatch_driver_roof", "driver_lid", (1.76, 18.59, -9.72),
          (8.9, 19.02, -3.22), "hatch")

    g.bone("hatch_rear", (6.95, 12.51, 24.11), hull)
    g.box("hatch_rear", "cargo_door", (-6.75, 8.11, 23.91), (6.96, 15.76, 24.46), "hatch")
    g.box("hatch_rear", "cargo_latch", (-5.93, 11.63, 24.40), (-4.55, 12.16, 24.63), "fitting")
    g.box(hull, "tow_eye", (-1.30, 6.32, 22.72), (1.30, 7.24, 24.64), "fitting")
    g.box(hull, "side_exhaust", (-10.53, 14.34, -1.06), (-9.87, 15.73, 6.15), "exhaust")
    centered_box(g, hull, "lamp", (-8.23, 13.43, -20.37), (.80, .70, .65), "lamp",
                 axis="x", angle=-10)


def turret(g):
    bone = "turret"
    x, z = .27, 11.45
    g.bone(bone, (x, 17.56, z), "hull")
    faceted_disc(g, bone, "turret_ring", (x, 17.50, z), 6.05, .68, "lower", "y", 12)
    faceted_disc(g, bone, "turret_wall", (x, 21.52, z), 6.48, 7.65, "turret", "y", 12)
    faceted_disc(g, bone, "turret_roof", (x, 25.40, z), 6.25, .63, "turret", "y", 12)
    g.bone("hatch_commander", (x, 25.66, z + 3.60), bone)
    centered_box(g, "hatch_commander", "commander_lid", (x, 25.67, z + .26),
                 (4.03, .25, 3.42), "hatch")

    # The small projection is the external silhouette of the ball mount and machine gun.
    g.bone("gun", (x, 21.48, 5.05), bone)
    faceted_disc(g, "gun", "ball_mount", (x, 21.48, 4.76), 1.73, 1.59, "mantlet", "z")
    centered_box(g, "gun", "machine_gun", (x, 21.48, 1.44), (.40, .41, 2.76), "gunmetal")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    running_gear(g)
    turret(g)


KHAKI = (139, 122, 80)
GREEN = (83, 96, 66)
BROWN = (113, 78, 56)
OCHRE = (183, 149, 75)
MATERIAL_SHADE = {
    "armor": 0, "turret": 0, "hatch": -3, "visor": -5,
    "lower": -25, "fender": -9, "mantlet": -14,
}
FITTINGS = {
    "fitting": (82, 78, 61), "lamp": (77, 74, 58), "exhaust": (93, 76, 59),
    "gunmetal": (65, 64, 56), "grille": (101, 98, 72), "suspension": (108, 102, 74),
}


def camouflage(x, y, z):
    # Broad patches cross plate edges. A narrower contrasting stripe winds over the deck.
    field = sin(.191 * z + .129 * y + .35 * sin(.35 * x))
    field += .65 * cos(.244 * x + .28 * y - .075 * z)
    field += .33 * sin(.127 * z - .385 * x)
    stripe_x = -1.6 + 3.1 * sin(.085 * z + .13 * y) + .28 * (y - 15)
    stripe_z = 4.2 + .42 * x + 2.9 * sin(.22 * x + .10 * y) + 1.20 * (y - 16)
    if abs(x - stripe_x) < .61 or abs(z - stripe_z) < .73:
        return OCHRE
    if field > .40:
        return GREEN
    if field < -.48:
        return BROWN
    return KHAKI


def wheel_paint(sample):
    _, y, z = sample.point
    cube = sample.cube
    dy, dz = y - cube.pivot[1], z - cube.pivot[2]
    radius = (cube.end[1] - cube.start[1]) / 2
    r = hypot(dy, dz) / radius
    if sample.face not in ("east", "west"):
        return (70, 67, 55) if cube.material != "road" else (59, 59, 51)
    if r < .26:
        return (140, 126, 88)
    if cube.material == "road":
        if r > .83:
            return (60, 59, 51)
        return (121, 111, 79) if r > .69 else (105, 99, 72)
    if r > .76:
        return (113, 105, 77)
    spoke = cos(6 * atan2(dy, dz))
    return (115, 106, 76) if spoke > .38 else (79, 76, 60)


def track_paint(sample):
    cube, face, u, v = sample.cube, sample.face, sample.u, sample.v
    if face in ("north", "south"):
        return (69, 65, 53)
    length = cube.end[2] - cube.start[2]
    along = v if face in ("up", "down") else u
    groove = (along * max(1, round(length / 1.34))) % 1
    if groove < .20:
        return (51, 49, 43)
    if face in ("east", "west"):
        return (78, 74, 62) if v < .60 else (62, 59, 51)
    if .14 < u < .86 and .36 < groove < .70:
        return (109, 101, 81)
    return (79, 75, 63)


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    shade = 0
    if material in MATERIAL_SHADE:
        color = camouflage(x, y, z)
        shade = MATERIAL_SHADE[material]
        edge = min(u, v, 1 - u, 1 - v)
        if cube.name == "crew_shell" and face in ("east", "west"):
            # Sparse rivets set into the long upper side plate.
            at_rivet = abs((z + 7.5) % 3.05 - 1.525) < .29
            if at_rivet and (v < .12 or v > .85):
                shade += 16
            elif v > .89:
                shade -= 13
        if material in ("hatch", "visor") and edge < .09:
            shade -= 18
        if material == "visor" and face == "up" and .15 < u < .85 and .40 < v < .64:
            color = (49, 47, 36)
        if material == "turret" and face in SIDE_FACES and v > .87:
            shade -= 13
        if material != "turret" and edge < .035 and rng.random() < .07:
            shade += 12
    elif material in ("road", "idler", "sprocket"):
        color = wheel_paint(sample)
    elif material == "track":
        color = track_paint(sample)
    else:
        color = FITTINGS[material]
        if material == "grille" and face == "up" and .09 < u < .91 and .10 < v < .90:
            shade -= 40 if int(v * 13) % 2 else 11
        if material == "lamp" and face == "north":
            color = (183, 171, 119)
        if material == "gunmetal" and face == "north":
            color = (43, 41, 36)
    return tuple(channel + shade for channel in color)
