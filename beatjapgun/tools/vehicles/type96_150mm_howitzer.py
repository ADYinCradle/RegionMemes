"""Type 96 15 cm howitzer in a spread-trail display pose.

Silhouette: Japanese wartime winter-trial photograph, TM-E 30-480 fig. 226,
and the shielded San Luis Obispo survivor. Wheel and tube scale follow the
Australian LHQ survey of 3 December 1943. Trail spread is estimated.
"""

from math import hypot, radians, sqrt, tan

SPEC = {
    "zh_cn": "九六式十五糎榴弹炮",
    "en_us": "Type 96 15 cm Howitzer",
    "preview_subtitle": "SPLIT-TRAIL CARRIAGE / RUBBER-SHOD SPOKED WHEELS",
    "texture_size": 512,
    "texels_per_unit": 1.65,
    "seed": 96150,
}

AXLE_Y = 10.49
WHEEL_X = 12.77
TRUNNION = (0, 21.1, 1.2)
TUBE_Y = 24.3
TRAIL_YAW = 9.1


def octagon(g, bone, name, center, radius, length, material, axis):
    """Four crossed bars give a solid, eight-sided silhouette."""
    axial = "xyz".index(axis)
    u, v = (axial + 1) % 3, (axial + 2) % 3
    for index, angle in enumerate((0, 45, 90, 135)):
        half = [0, 0, 0]
        half[axial] = length / 2 - index * .012
        half[u] = radius
        half[v] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{index + 1}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def rim(g, bone, name, center, outer, inner, depth, material, axis, facets):
    """Tangent bars leave real gaps between the spokes and inside the muzzle."""
    axial = "xyz".index(axis)
    radial, tangent = (axial + 1) % 3, (axial + 2) % 3
    half_side = outer * tan(radians(180 / facets))
    for index in range(facets):
        lo, hi = list(center), list(center)
        # Offset the facing ends so adjacent bars have no coplanar overlap.
        half_depth = depth / 2 - index * .004
        lo[axial] -= half_depth
        hi[axial] += half_depth
        lo[radial] += inner
        hi[radial] += outer
        lo[tangent] -= half_side
        hi[tangent] += half_side
        g.box(bone, f"{name}_{index + 1:02}", tuple(lo), tuple(hi), material,
              axis=axis, angle=index * 360 / facets, pivot=center)


def wheel(g, side, sign):
    x = sign * WHEEL_X
    center = (x, AXLE_Y, 0)
    bone = f"wheel_{side}"
    g.bone(bone, center, "hull")
    rim(g, bone, f"tyre_{side}", center, AXLE_Y, 9.31, 2.34, "rubber", "x", 12)
    rim(g, bone, f"felloe_{side}", center, 9.52, 8.14, 1.97, "felloe", "x", 12)

    for index in range(6):
        g.box(bone, f"spoke_{side}_{index + 1}",
              (x - .64, AXLE_Y - 8.57, -.55), (x + .64, AXLE_Y + 8.57, .55),
              "spoke", axis="x", angle=15 + 30 * index, pivot=center)

    octagon(g, bone, f"brake_drum_{side}", (x - .79 * sign, AXLE_Y, 0),
            3.02, 1.77, "shadow", "x")
    octagon(g, bone, f"hub_{side}", (x + .72 * sign, AXLE_Y, 0),
            2.30, 1.92, "casting", "x")
    octagon(g, bone, f"hub_cap_{side}", (x + 1.76 * sign, AXLE_Y, 0),
            1.25, .65, "steel", "x")


def trail(g, side, sign):
    bone = f"trail_{side}"
    x_hinge, z_hinge = sign * 5.04, 4.75
    hinge = (x_hinge, 9.15, z_hinge)
    g.bone(bone, hinge, "hull")
    yaw = sign * TRAIL_YAW
    slope = tan(radians(yaw))

    def along(name, z0, z1, y0, y1, half_width, material):
        g.box(bone, f"{name}_{side}", (x_hinge - half_width, y0, z0),
              (x_hinge + half_width, y1, z1), material, axis="y", angle=yaw, pivot=hinge)

    along("hinge_cheek", 1.78, 10.36, 6.45, 11.3, 2.23, "casting")
    octagon(g, bone, f"trail_pin_{side}", (x_hinge, 11.3, z_hinge), 1.38, .75, "steel", "y")

    # The short neck descends to the long, almost level riveted box girder.
    neck_z = 11.2
    neck_x = x_hinge + slope * (neck_z - z_hinge)
    g.box(bone, f"trail_neck_{side}", (neck_x - 1.88, 4.39, 4.6),
          (neck_x + 1.88, 7.71, 17.8), "trail", axis="x", angle=29)
    along("trail_girder", 14.55, 66.35, 2.06, 5.35, 1.88, "trail")
    along("spade_socket", 63.42, 70.99, 1.14, 4.73, 2.12, "casting")
    along("spade", 66.04, 71.53, 0, 1.55, 2.83, "shadow")
    along("spade_lip", 69.68, 71.54, 1.22, 3.35, 2.77, "steel")
    along("strap_forward", 26.45, 27.60, 1.87, 5.62, 2.04, "casting")
    along("strap_rear", 53.80, 54.94, 1.87, 5.62, 2.04, "casting")
    along("carry_grip", 57.10, 60.31, 5.33, 6.18, .54, "steel")


def carriage(g):
    g.box("hull", "axle_beam", (-12.1, 8.85, -1.4), (12.1, 12.1, 1.46), "shadow")
    g.box("hull", "lower_carriage", (-7.18, 8.43, -4.56), (7.18, 13.07, 5.64), "casting")
    g.box("hull", "turntable", (-5.73, 12.77, -3.90), (5.73, 15.27, 7.04), "shadow")
    for side, sign in (("l", -1), ("r", 1)):
        xa, xb = sorted((2.95 * sign, 5.42 * sign))
        g.box("hull", f"saddle_cheek_{side}", (xa, 14.15, -3.15),
              (xb, 21.73, 5.93), "casting")
        octagon(g, "hull", f"trunnion_cap_{side}", (sign * 5.37, *TRUNNION[1:]),
                1.76, 1.12, "steel", "x")
        xa, xb = sorted((6.15 * sign, 11.40 * sign))
        g.box("hull", f"leaf_pack_{side}", (xa, 12.06, -1.48), (xb, 13.11, 1.51), "shadow")
        g.box("hull", f"leaf_cap_{side}", (xa + .58, 13.00, -1.08), (xb - .58, 13.58, 1.12),
              "casting")
        wheel(g, side, sign)
        trail(g, side, sign)

        control = (sign * 6.18, 15.85, 6.05 if sign < 0 else 8.62)
        rim(g, "hull", f"handwheel_{side}", control, 1.86, 1.34, .55, "steel", "x", 8)
        x, y, z = control
        g.box("hull", f"handwheel_spoke_{side}", (x - .24, y - 1.55, z - .27),
              (x + .24, y + 1.55, z + .27), "steel", axis="x", angle=35, pivot=control)


def shield(g):
    # A swept shield sits ahead of the trunnions. Its center hood clears the tube.
    pivot = (0, 19.4, -4.4)
    g.bone("shield", pivot, "hull")

    def plate(name, x0, x1, y0, y1):
        g.box("shield", name, (x0, y0, -4.68), (x1, y1, -4.11), "shield",
              axis="x", angle=12, pivot=pivot)

    for side, sign in (("l", -1), ("r", 1)):
        xa, xb = sorted((3.78 * sign, 11.44 * sign))
        plate(f"shield_shoulder_{side}", xa, xb, 22.15, 32.45)
        xa, xb = sorted((11.44 * sign, 12.18 * sign))
        plate(f"shield_corner_{side}", xa, xb, 22.38, 31.93)
        xa, xb = sorted((4.27 * sign, 8.47 * sign))
        plate(f"shield_apron_{side}", xa, xb, 12.9, 22.15)

        xa, xb = sorted((3.78 * sign, 4.34 * sign))
        g.box("shield", f"hood_cheek_{side}", (xa, 26.57, -4.50),
              (xb, 31.67, .97), "shade", axis="x", angle=12, pivot=pivot)
        xa, xb = sorted((6.40 * sign, 7.07 * sign))
        g.box("shield", f"shield_stay_{side}", (xa, 12.26, -.66),
              (xb, 26.54, .06), "shadow", axis="x", angle=-23)

    g.box("shield", "hood_crown", (-4.34, 30.93, -4.68), (4.34, 31.60, 1.0), "shield",
          axis="x", angle=12, pivot=pivot)
    plate("hood_brow", -3.78, 3.78, 29.95, 31.43)


def barrel(g):
    bone = "barrel"
    g.bone(bone, TRUNNION, "hull")

    def tube(name, start, end, radius, material):
        octagon(g, bone, name, (0, TUBE_Y, (start + end) / 2),
                radius, end - start, material, "z")

    tube("tube_front", -35.06, -12.08, 1.92, "tube")
    tube("tube_taper", -12.62, -7.95, 2.12, "tube")
    tube("tube_shoulder", -8.43, -5.33, 2.46, "tube")
    tube("tube_jacket", -5.74, 17.47, 2.94, "tube")
    tube("front_band", -13.08, -11.85, 2.33, "casting")
    tube("rear_band", 12.18, 13.40, 3.14, "casting")
    tube("breech_ring", 16.11, 19.84, 3.27, "casting")
    tube("breech_cap", 19.30, 20.73, 2.62, "steel")
    rim(g, bone, "muzzle_swell", (0, TUBE_Y, -35.64), 2.14, 1.19, 1.55, "muzzle", "z", 8)

    g.box(bone, "recoil_cradle", (-2.91, 17.65, -23.05), (2.91, 21.28, 15.76), "shade")
    g.box(bone, "cradle_nose", (-3.01, 17.51, -23.57), (3.01, 21.37, -21.62), "casting")
    g.box(bone, "cradle_slide", (-2.21, 20.68, -20.91), (2.21, 22.08, 17.25), "shadow")
    g.box(bone, "forward_saddle", (-2.44, 20.82, -13.0), (2.44, 23.92, -11.81), "casting")
    g.box(bone, "rear_saddle", (-3.14, 20.74, 11.98), (3.14, 23.91, 13.61), "casting")
    g.box(bone, "breech_handle", (2.61, 24.47, 18.15), (3.15, 28.78, 18.90), "steel",
          axis="z", angle=-25)
    g.box(bone, "handle_grip", (3.26, 28.28, 18.13), (4.25, 28.89, 18.93), "shadow")


def build(g):
    g.bone("root")
    g.bone("hull")
    carriage(g)
    shield(g)
    barrel(g)


COLORS = {
    "shield": (139, 132, 87),
    "trail": (135, 128, 86),
    "casting": (125, 121, 83),
    "shade": (116, 113, 76),
    "tube": (131, 125, 81),
    "felloe": (128, 120, 82),
    "spoke": (144, 132, 93),
    "steel": (112, 110, 85),
    "shadow": (90, 90, 66),
    "muzzle": (124, 119, 85),
    "rubber": (57, 56, 49),
}


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    u, v = sample.u, sample.v
    material = cube.material
    color = COLORS[material]
    tone = 6 if face == "up" else -7 if face == "down" else 0
    if material == "trail" and face in ("east", "west"):
        # Straight web flange seams and a few flush fasteners stay legible at distance.
        tone += -17 if .72 < v < .90 else 8 if v < .21 else 0
        if .25 < v < .56 and ((z + x * .16) % 6.7) < .68:
            tone -= 20
    elif cube.name.startswith("shield_shoulder") and face in ("north", "south"):
        if 22.6 < y < 23.35 or 31.48 < y < 32.11:
            tone -= 13
        if 27.7 < y < 28.55 and (5.8 < abs(x) < 6.75 or 9.84 < abs(x) < 10.81):
            tone -= 25
    elif material == "felloe" and face in ("east", "west"):
        if .18 < u < .82 and .35 < v < .60:
            tone -= 15
    elif material == "rubber":
        if face in ("east", "west"):
            tone -= 4
        else:
            tone += 9 if .19 < v < .81 else 0
    elif material in ("casting", "shade", "steel") and v < .20:
        tone += 5
    elif material == "muzzle" and face == "north":
        tone += 14
    elif material == "tube":
        tone += 5 if y > TUBE_Y + .80 else -7 if y < TUBE_Y - .85 else 0
        if cube.name.startswith("tube_front_") and face == "north" and hypot(x, y - TUBE_Y) < 1.42:
            color = (42, 41, 32)

    if material in ("shield", "trail", "steel", "casting") and min(u, v, 1 - u, 1 - v) < .15:
        if rng.random() < .026:
            tone += 9
    return tuple(channel + tone for channel in color)
