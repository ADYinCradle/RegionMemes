"""Standard, unbraked sFH 18 with the box trails spread for firing."""

from math import cos, pi, radians, sin, tan

SPEC = {
    "zh_cn": "sFH 18 十五榴",
    "en_us": "15 cm sFH 18",
    "preview_subtitle": "STANDARD MUZZLE / DEPLOYED SPLIT TRAILS",
    "texture_size": 512,
    "texels_per_unit": 2,
    "seed": 18150,
}

# One metre = 16 units. Travel width is 2.23 m at the tyres. The deployed
# trails extend beyond that envelope. See TM-E 30-451, figures 37 and 38.
AXLE_HEIGHT = 11.36
TRUNNION = (0, 21.0, -2.1)


def prism(g, bone, name, center, radius, depth, material, axis, sides=8):
    """Fill a faceted silhouette with crossed bars and stagger the caps."""
    along = "xyz".index(axis)
    u, v = (along + 1) % 3, (along + 2) % 3
    for n in range(sides // 2):
        half = [0, 0, 0]
        half[along] = depth / 2 - .012 * n
        half[u] = radius
        half[v] = radius * tan(pi / sides)
        g.box(bone, f"{name}_{n + 1}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=n * 360 / sides, pivot=center)


def annulus(g, bone, name, center, outer, inner, width, material, axis, sides):
    """Form an open faceted ring from the flat segments around its perimeter."""
    along = "xyz".index(axis)
    radial, tangent = (along + 1) % 3, (along + 2) % 3
    half_facet = outer * tan(pi / sides)
    for n in range(sides):
        start, end = list(center), list(center)
        half_width = width / 2 - .006 * n
        start[along], end[along] = center[along] - half_width, center[along] + half_width
        start[radial], end[radial] = center[radial] + inner, center[radial] + outer
        start[tangent], end[tangent] = center[tangent] - half_facet, center[tangent] + half_facet
        g.box(bone, f"{name}_{n + 1:02}", start, end, material,
              axis=axis, angle=n * 360 / sides, pivot=center)


def wheel(g, side, sign):
    bone = f"wheel_{side}"
    x = 15.87 * sign
    center = (x, AXLE_HEIGHT, 0)
    g.bone(bone, center, "hull")
    annulus(g, bone, f"{side}_solid_tyre", center, AXLE_HEIGHT, 9.41, 3.94, "rubber", "x", 12)
    annulus(g, bone, f"{side}_rim", center, 9.56, 7.02, 3.34, "rim", "x", 12)
    for n in range(8):
        g.box(bone, f"{side}_web_{n + 1}", (x - 1.11, AXLE_HEIGHT + 2.45, -1.43),
              (x + 1.11, AXLE_HEIGHT + 7.42, 1.43), "cast",
              axis="x", angle=22.5 + 45 * n, pivot=center)
    prism(g, bone, f"{side}_hub", center, 3.7, 3.24, "rim", "x")
    prism(g, bone, f"{side}_hub_cap", (x + 1.71 * sign, AXLE_HEIGHT, 0),
          2.53, .49, "hub", "x")


def trail(g, side, sign):
    bone = f"trail_{side}"
    hinge = (5.95 * sign, 8.8, 5.3)
    g.bone(bone, hinge, "hull")

    def box(name, x0, x1, y0, y1, z0, z1, material="trail"):
        x, _, z = hinge
        left, right = sorted((x + sign * x0, x + sign * x1))
        g.box(bone, f"{side}_{name}", (left, y0, z + z0), (right, y1, z + z1),
              material, axis="y", angle=24 * sign, pivot=hinge)

    # The deeper hinge casting steps down into a long riveted box section.
    box("hinge_cheek", -3.1, 3.0, 4.1, 12.0, -2, 9.3, "cast")
    box("trail_web", -2.52, 2.46, 1.94, 6.8, 6.9, 58.5)
    box("upper_flange", -2.66, 2.61, 6.78, 7.34, 7.1, 33.2, "flange")
    box("lower_flange", -2.65, 2.6, 1.76, 2.22, 11.8, 57.9, "flange")
    box("shoulder", -2.62, 2.6, 6.55, 9.35, 6.6, 16.8)
    box("shoulder_end", -2.51, 2.49, 6.8, 8.1, 16.0, 23.8)
    box("trail_tail", -2.14, 2.04, 1.72, 5.37, 57.5, 63.9)
    box("spade_socket", -3.2, 3.15, 1.18, 4.41, 55.9, 61.4, "cast")
    box("spade_web", -4.05, 4.0, .57, 3.8, 61.0, 64.6, "spade")
    box("spade_toe", -4.18, 4.13, 0, .67, 58.7, 64.6, "spade")
    box("handle_inner", -1.61, -1.05, 5.19, 6.43, 59.1, 60.06, "hub")
    box("handle_outer", 1.04, 1.6, 5.19, 6.43, 59.1, 60.06, "hub")
    box("handle_grip", -1.61, 1.6, 6.4, 6.89, 59.03, 60.16, "hub")


def carriage(g):
    g.box("hull", "axle", (-15.3, 9.55, -1.64), (15.3, 13.17, 1.64), "cast")
    g.box("hull", "lower_saddle", (-9.12, 7.05, -5.5), (9.12, 13.42, 7.52), "cast")
    g.box("hull", "saddle_crown", (-5.65, 13.03, -6.1), (5.65, 16.05, 5.4), "flange")
    g.box("hull", "front_apron", (-4.42, 8.85, -7.16), (4.42, 13.72, -4.82), "trail")
    for side, sign in (("l", -1), ("r", 1)):
        def box(name, x0, x1, y0, y1, z0, z1, material="cast", **rotation):
            left, right = sorted((sign * x0, sign * x1))
            g.box("hull", f"{side}_{name}", (left, y0, z0), (right, y1, z1),
                  material, **rotation)

        box("pedestal", 3.35, 6.04, 14.35, 21.65, -5.25, 1.65)
        box("pedestal_gusset", 3.38, 5.72, 14.7, 17.15, .39, 6.38,
            axis="x", angle=28)
        prism(g, "hull", f"{side}_trunnion_bearing",
              (5.26 * sign, TRUNNION[1], TRUNNION[2]), 2.48, 2.4, "flange", "x")
        prism(g, "hull", f"{side}_trail_pin", (5.95 * sign, 12.02, 5.3),
              1.38, 1.03, "hub", "y")
        wheel(g, side, sign)
        trail(g, side, sign)

    # Keep the handwheel and sight visually secondary to the barrel and cradle.
    g.box("hull", "sight_bracket", (-7.51, 17.3, -1.2), (-5.4, 20.1, 1.03), "cast")
    g.box("hull", "sight_post", (-7.62, 19.88, -.93), (-6.5, 24.95, .52), "hub")
    g.box("hull", "sight_head", (-8.05, 24.65, -1.48), (-5.87, 25.62, .49), "cast")
    for name, start, end in (
        ("top", (-8.03, 19.19, 1.55), (-7.41, 19.71, 5.53)),
        ("bottom", (-8.03, 15.82, 1.55), (-7.41, 16.34, 5.53)),
        ("front", (-8.04, 16.32, 1.57), (-7.42, 19.21, 2.08)),
        ("back", (-8.04, 16.32, 5.0), (-7.42, 19.21, 5.51)),
        ("spindle", (-8.55, 17.53, 3.31), (-5.6, 18.05, 3.8)),
    ):
        g.box("hull", f"handwheel_{name}", start, end, "hub")


def gun(g):
    bone = "barrel"
    g.bone(bone, TRUNNION, "hull")

    def tube(name, y, start, end, radius, material):
        prism(g, bone, name, (0, y, (start + end) / 2), radius, end - start, material, "z")

    # Continue the tube profile across a shallow, dark-ended muzzle recess.
    tube("barrel_forward", 21.0, -58.06, -37.5, 1.86, "muzzle_recess")
    annulus(g, bone, "muzzle_lip", (0, 21.0, -58.29),
            1.86, 1.19, .52, "tube", "z", 8)
    tube("barrel_mid", 21.0, -38.1, -21.6, 2.17, "tube")
    tube("barrel_jacket", 21.0, -22.45, 6.2, 2.94, "tube")
    tube("jacket_lip", 21.0, -22.45, -21.28, 3.13, "flange")
    g.box(bone, "breech_ring", (-3.9, 17.28, 5.31), (3.89, 24.41, 12.35), "cast")
    g.box(bone, "breech_face", (-3.12, 18.13, 12.31), (3.24, 23.65, 12.66), "hub")
    g.box(bone, "breech_block", (-3.28, 19.47, 12.58), (3.37, 22.24, 12.81), "oiled")
    g.box(bone, "cradle", (-3.47, 14.33, -18.7), (3.47, 18.71, 6.32), "cast")
    tube("lower_recoil_housing", 16.22, -24.2, -9.29, 1.92, "tube")
    tube("lower_recoil_cap", 16.22, -24.53, -23.83, 1.98, "hub")
    tube("upper_cylinder", 25.53, -15.62, 8.27, 1.82, "tube")
    tube("upper_cylinder_cap", 25.53, -15.96, -15.09, 1.91, "flange")
    g.box(bone, "upper_front_saddle", (-1.66, 23.33, -12.85), (1.66, 24.66, -11.12),
          "cast")
    g.box(bone, "upper_rear_saddle", (-1.67, 23.55, 5.85), (1.67, 24.65, 7.32),
          "cast")


def build(g):
    g.bone("root")
    g.bone("hull")
    carriage(g)
    gun(g)


COLORS = {
    "tube": (95, 103, 105),
    "muzzle_recess": (95, 103, 105),
    "cast": (83, 92, 94),
    "trail": (88, 98, 99),
    "flange": (99, 109, 110),
    "spade": (76, 84, 83),
    "rim": (93, 103, 104),
    "hub": (104, 111, 111),
    "oiled": (64, 71, 73),
    "rubber": (47, 49, 49),
}


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    material = cube.material
    _, y, z = sample.point
    u, v = sample.u, sample.v
    color = COLORS[material]
    tone = 3 if face == "up" else -5 if face == "down" else 0

    if material == "muzzle_recess" and face == "north":
        color = (33, 37, 39)
    elif material == "trail" and face in ("east", "west"):
        if cube.name.endswith("_trail_web"):
            tone += 5 if v < .26 else 0
            if v > .78:
                tone -= 8
            if .07 < v < .23 and int(u * 22) != int(u * 22 + .20):
                tone += 12
        elif v > .78:
            tone -= 6
    elif material == "rim" and face in ("east", "west"):
        radius = ((y - AXLE_HEIGHT) ** 2 + z * z) ** .5
        if radius > 9.05:
            tone += 9
        elif 7.0 < radius < 7.85:
            tone -= 7
    elif material == "rubber" and face in ("east", "west"):
        radius = ((y - AXLE_HEIGHT) ** 2 + z * z) ** .5
        tone += 4 if radius < 10.2 else 0

    # A sparse one-texel edge scuff keeps large painted faces clean.
    if material in ("flange", "spade", "hub") and min(u, v, 1 - u, 1 - v) < .09:
        if rng.random() < .13:
            tone += 8
    return tuple(channel + tone for channel in color)
