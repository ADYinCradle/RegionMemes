"""Chinese-service Bofors M1930 mountain gun, in its assembled ground pose."""

from math import atan2, degrees, hypot, pi, sqrt, tan

SPEC = {
    "zh_cn": "博福斯 75 mm 山炮",
    "en_us": "Bofors 75 mm Mountain Gun",
    "preview_title": "Bofors 75 mm Mountain Gun",
    "preview_subtitle": "M1930 / NATIONAL REVOLUTIONARY ARMY",
    "texture_size": 512,
    "texels_per_unit": 3,
    "seed": 193075,
}

# 16 model units per metre. The overall envelope uses the brief's estimates.
AXLE_Y = 7.68
TRUNNION = (0, 13.15, 0.35)


def octagon(g, bone, name, center, radius, depth, material, axis):
    """Make a faceted octagonal section from four crossed bars."""
    ai = "xyz".index(axis)
    u, v = (ai + 1) % 3, (ai + 2) % 3
    for i in range(4):
        extent = [0, 0, 0]
        extent[ai] = depth / 2 - .009 * i
        extent[u] = radius
        extent[v] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i + 1}", tuple(c - e for c, e in zip(center, extent)),
              tuple(c + e for c, e in zip(center, extent)),
              material, axis=axis, angle=45 * i, pivot=center)


def y_z_beam(g, bone, name, left, right, a, b, thickness, material):
    """Connect two (Y, Z) stations with a plate or beam."""
    y, z = ((a[i] + b[i]) / 2 for i in range(2))
    dy, dz = b[0] - a[0], b[1] - a[1]
    half = hypot(dy, dz) / 2
    g.box(bone, name, (left, y - thickness / 2, z - half),
          (right, y + thickness / 2, z + half), material,
          axis="x", angle=-degrees(atan2(dy, dz)))


def wheel(g, side, sign):
    bone = f"wheel_{side}"
    x = 9.15 * sign
    center = (x, AXLE_Y, 0)
    g.bone(bone, center, "hull")

    # One ring of felloes, with the iron tire painted across its outer edge.
    half_chord = AXLE_Y * tan(pi / 16)
    for i in range(16):
        half_width = .56 - .012 * (i % 2)
        g.box(bone, f"{bone}_rim_{i + 1:02}", (x - half_width, 14.56, -half_chord),
              (x + half_width, 2 * AXLE_Y, half_chord), "rim",
              axis="x", angle=22.5 * i, pivot=center)

    # Six diametric bars form twelve open spokes. The hub covers their crossings.
    for i in range(6):
        half_width = .33 - .008 * i
        g.box(bone, f"{bone}_spokes_{i + 1}", (x - half_width, AXLE_Y - 7.02, -.28),
              (x + half_width, AXLE_Y + 7.02, .28), "spoke",
              axis="x", angle=15 + 30 * i, pivot=center)

    octagon(g, bone, f"{bone}_hub", (x + .06 * sign, AXLE_Y, 0), 1.49, 1.88, "hub", "x")
    octagon(g, bone, f"{bone}_axle_cap", (x + 1.02 * sign, AXLE_Y, 0), .73, .46, "steel", "x")


def carriage(g):
    g.box("hull", "axle", (-9.25, 7.12, -.6), (9.25, 8.24, .6), "steel")
    g.box("hull", "saddle", (-2.95, 7.36, -2.95), (2.95, 10.55, 3.92), "carriage")

    for side, sign in (("l", -1), ("r", 1)):
        left, right = sorted((1.78 * sign, 2.9 * sign))
        y_z_beam(g, "hull", f"cheek_{side}", left, right,
                 (9.06, 2.72), (13.55, .34), 2.48, "carriage")
        octagon(g, "hull", f"trunnion_cap_{side}",
                (2.74 * sign, TRUNNION[1], TRUNNION[2]), 1.03, .74, "hub", "x")

    # The pin joins a single rear box trail to the two cheeks of the forward frame.
    g.bone("trail_front", (0, AXLE_Y, 0), "hull")
    g.bone("trail_rear", (0, 5.47, 13.6), "trail_front")
    for side, (left, right) in (("l", (-2.6, -1.47)), ("r", (1.47, 2.6))):
        y_z_beam(g, "trail_front", f"forward_rail_{side}", left, right,
                 (8.0, .48), (5.52, 13.68), 2.82, "carriage")
    y_z_beam(g, "trail_front", "front_crosspiece", -2.63, 2.63,
             (6.0, 11.55), (5.5, 13.86), 2.72, "carriage")
    y_z_beam(g, "trail_front", "splice_band", -2.7, 2.7,
             (5.66, 12.65), (5.42, 13.81), 2.88, "hub")
    y_z_beam(g, "trail_rear", "rear_box_trail", -2.14, 2.14,
             (5.38, 13.65), (1.8, 30.68), 2.24, "carriage")
    y_z_beam(g, "trail_rear", "drag_spade", -3.12, 3.12,
             (.43, 31.78), (2.57, 29.8), 1.14, "steel")
    g.box("trail_rear", "spade_toe", (-3.24, .04, 31.24), (3.24, .40, 32.04), "steel")
    g.box("trail_rear", "draw_eye_base", (-1.25, 1.08, 30.37),
          (1.25, 2.47, 32.6), "carriage")
    for side, (left, right) in (("l", (-.96, -.51)), ("r", (.51, .96))):
        g.box("trail_rear", f"draw_eye_{side}", (left, 1.42, 32.5),
              (right, 2.05, 34.92), "hub")
    g.box("trail_rear", "draw_eye_tip", (-.95, 1.45, 34.59), (.95, 2.02, 35.12), "hub")

    # A single small handwheel behind the left cheek.
    g.box("hull", "handwheel_shaft", (-4.16, 10.22, 4.16), (-2.36, 10.77, 4.71), "steel")
    center = (-4.03, 10.50, 4.44)
    for i in range(8):
        half_width = .18 - .012 * (i % 2)
        g.box("hull", f"handwheel_rim_{i + 1}", (-4.03 - half_width, 11.72, 3.85),
              (-4.03 + half_width, 11.92, 5.03), "steel",
              axis="x", angle=45 * i, pivot=center)
    g.box("hull", "handwheel_crossbar", (-4.08, 9.20, 4.31),
          (-3.87, 11.80, 4.57), "steel")


def shield(g):
    g.bone("shield", (0, 8.25, -5.20), "hull")
    for side, (left, right) in (("l", (-7.52, -1.72)), ("r", (1.72, 7.52))):
        # The plate stands nearly vertical low down and sweeps back above the axle.
        y_z_beam(g, "shield", f"shield_{side}_lower", left, right,
                 (5.02, -5.02), (8.84, -5.26), .35, "shield")
        y_z_beam(g, "shield", f"shield_{side}_middle", left, right,
                 (8.75, -5.25), (13.37, -4.30), .35, "shield")
        y_z_beam(g, "shield", f"shield_{side}_upper", left, right,
                 (13.26, -4.32), (17.31, -1.18), .35, "shield")
        x = (right + left) * .34
        y_z_beam(g, "shield", f"shield_{side}_stay", x - .25, x + .25,
                 (8.04, .15), (13.71, -3.95), .51, "carriage")

        flap = f"hatch_shield_{side}"
        g.bone(flap, (x, 5.06, -5.12), "shield")
        y_z_beam(g, flap, f"shield_{side}_apron", left + .15, right - .15,
                 (1.40, -5.72), (5.06, -5.09), .30, "shield_flap")
        for i, hinge in enumerate((left + 1.05, right - 1.03), 1):
            g.box(flap, f"shield_{side}_hinge_{i}", (hinge - .40, 4.91, -5.39),
                  (hinge + .40, 5.20, -4.92), "hub")

    # The continuous upper lip forms the roof of the central window.
    y_z_beam(g, "shield", "shield_crown", -7.36, 7.36,
             (17.20, -1.28), (19.09, .19), .35, "shield")


def barrel(g):
    g.bone("barrel", TRUNNION, "hull")

    # A level barrel keeps the short upper recuperator distinct in the silhouette.
    for name, y, front, rear, radius, material in (
        ("tube", TRUNNION[1], -22.47, -9.83, .93, "tube"),
        ("tube_shoulder", TRUNNION[1], -10.02, -4.61, 1.15, "tube"),
        ("muzzle", TRUNNION[1], -22.48, -21.76, 1.06, "muzzle"),
        ("collar", TRUNNION[1], -4.91, -3.19, 1.31, "hub"),
        ("upper_recuperator", 15.04, -10.71, -.10, .70, "carriage"),
        ("recuperator_head", 15.04, -11.06, -9.92, .83, "hub"),
    ):
        octagon(g, "barrel", name, (0, y, (front + rear) / 2),
                radius, rear - front, material, "z")

    g.box("barrel", "breech", (-1.49, 11.66, -3.28), (1.49, 14.64, 3.07), "carriage")
    g.box("barrel", "cradle", (-1.20, 10.89, -15.95), (1.20, 12.42, 2.6), "steel")
    g.box("barrel", "breech_lever", (1.12, 13.02, 1.64), (2.26, 13.55, 2.2), "steel")


def build(g):
    g.bone("root")
    g.bone("hull")
    for side, sign in (("l", -1), ("r", 1)):
        wheel(g, side, sign)
    carriage(g)
    shield(g)
    barrel(g)


PALETTE = {
    "shield": (103, 110, 81), "shield_flap": (91, 99, 73),
    "carriage": (83, 93, 69), "tube": (83, 91, 73),
    "muzzle": (103, 107, 87), "rim": (92, 94, 72), "spoke": (101, 101, 75),
    "hub": (93, 99, 77), "steel": (64, 70, 60),
}
FACE_SHADE = {"up": 8, "north": 2, "east": 0, "west": -1, "south": -4, "down": -9}


def paint(sample, rng):
    material = sample.cube.material
    face, u, v = sample.face, sample.u, sample.v
    color = PALETTE[material]
    shade = FACE_SHADE[face] + rng.randint(-1, 1)

    if material == "rim":
        if face == "up" or face in ("east", "west") and v < .40:
            color = PALETTE["steel"]
        elif face in ("east", "west"):
            shade += 5 * (v < .75)
    elif material in ("shield", "shield_flap") and face in ("up", "down"):
        edge = min(u, 1 - u)
        y = sample.point[1]
        shade = (3 if face == "up" else -5) + shade // 4
        shade += 6 * (edge < .075)
        if material == "shield_flap":
            shade -= 6 * (y < 1.75)
        elif sample.cube.name.endswith(("lower", "upper")):
            pin_y = 5.68 if sample.cube.name.endswith("lower") else 16.61
            shade += 17 * any(hypot((u - x) * 5.8, y - pin_y) < .23 for x in (.13, .86))
    elif material == "carriage":
        if face in ("east", "west"):
            shade += 6 * (v < .25) - 8 * (v > .76)
    elif material == "tube" and face in ("east", "west"):
        shade += 5 * (v < .51)
    elif material == "muzzle" and face == "north":
        x, y, _ = sample.point
        color = (34, 37, 31) if hypot(x, y - TRUNNION[1]) < .55 else (114, 117, 98)
    return tuple(channel + shade for channel in color)
