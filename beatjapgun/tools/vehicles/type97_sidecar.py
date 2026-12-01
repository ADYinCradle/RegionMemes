"""Rikuo Type 97 with a left-hand sidecar, at 16 units per metre.

Overall dimensions follow the Hiroshima City Transportation Museum catalogue
(no. 7204). The Motorworld Rikuo and period photographs inform the bodywork.
"""

from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tan


SPEC = {
    "zh_cn": "九七式挎斗摩托",
    "en_us": "Type 97 Sidecar Motorcycle",
    "preview_title": "Type 97 Sidecar Motorcycle",
    "preview_subtitle": "RIKUO / LEFT-HAND SIDECAR",
    "texture_size": 512,
    "texels_per_unit": 3.2,
    "seed": 970037,
}

BIKE_X = 7.1
FRONT = (BIKE_X, 5.58, -12.8)
REAR = (BIKE_X, 5.58, 12.8)
SIDE = (-12.87, 5.58, 9.45)
TUB_X = -7.06


def member(g, bone, name, start, end, width, thickness, material, axis="x"):
    """Join two points in a plane with a single bar or sheet-metal facet."""
    along = "xyz".index(axis)
    u, v = (along + 1) % 3, (along + 2) % 3
    du, dv = end[u] - start[u], end[v] - start[v]
    center = tuple((a + b) / 2 for a, b in zip(start, end))
    half = [0.0, 0.0, 0.0]
    half[along], half[u], half[v] = width / 2, thickness / 2, hypot(du, dv) / 2
    g.box(bone, name, tuple(c - h for c, h in zip(center, half)),
          tuple(c + h for c, h in zip(center, half)), material,
          axis=axis, angle=degrees(atan2(-du, dv)))


def disc(g, bone, name, center, radius, depth, material, axis="x"):
    """An octagonal cap, with staggered faces where the four bars overlap."""
    along = "xyz".index(axis)
    u, v = (along + 1) % 3, (along + 2) % 3
    for i, angle in enumerate((0, 45, 90, 135)):
        half = [0.0, 0.0, 0.0]
        half[along] = depth / 2 - .012 * i
        half[u], half[v] = radius, radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def band(g, bone, name, center, radius, thickness, width, start, end, pieces, material):
    """A thin ring or fender arc around a wheel axle."""
    x, y, z = center
    step = (end - start) / pieces
    half_span = radius * tan(radians(step / 2)) + .009
    for i in range(pieces):
        # Offset alternating edges so overlapping joins have distinct side faces.
        half_width = width / 2 - .012 * (i % 2)
        g.box(bone, f"{name}_{i:02}", (x - half_width, y + radius - thickness, z - half_span),
              (x + half_width, y + radius, z + half_span), material,
              axis="x", angle=start + step * (i + .5), pivot=center)


def wheel(g, bone, center, width):
    x, y, z = center
    g.bone(bone, center, "hull")
    band(g, bone, f"{bone}_tire", center, 5.58, 1.21, width, -15, 345, 12, "rubber")
    band(g, bone, f"{bone}_rim", center, 4.42, .43, width * .69, -15, 345, 12, "rim")
    for i in range(6):
        dish = .19 if i % 2 else -.19
        g.box(bone, f"{bone}_spokes_{i}", (x + dish - .085, y - 4.13, z - .087),
              (x + dish + .085, y + 4.13, z + .087), "spoke",
              axis="x", angle=i * 30 + 11, pivot=center)
    disc(g, bone, f"{bone}_hub", center, 1.03, width + .17, "hub")
    g.box(bone, f"{bone}_axle", (x - width / 2 - .53, y - .35, z - .35),
          (x + width / 2 + .53, y + .35, z + .35), "steel", axis="x", angle=45)


def motorcycle(g):
    x = BIKE_X
    hull = "hull"

    def box(name, start, end, material, **rotation):
        g.box(hull, name, (start[0] + x, *start[1:]), (end[0] + x, *end[1:]), material, **rotation)

    for side, off in (("left", -1.15), ("right", 1.15)):
        for name, (ya, za), (yb, zb) in (
            ("down_tube", (14.95, -8.15), (4.22, -5.94)),
            ("cradle", (4.22, -6.02), (4.18, 4.15)),
            ("lower_stay", (4.18, 4.04), (5.58, 12.8)),
            ("upper_stay", (13.02, 2.77), (5.58, 12.8)),
        ):
            member(g, hull, f"{side}_{name}", (x + off, ya, za), (x + off, yb, zb),
                   .51, .52, "frame")
    member(g, hull, "backbone", (x, 15.2, -8.7), (x, 12.64, 3.8), 1.04, .84, "frame")
    box("gearcase", (-1.53, 5.48, 2.02), (1.52, 8.21, 5.12), "case")
    box("toolbox", (-1.6, 8.21, 4.46), (1.59, 11.1, 7.3), "panel")
    disc(g, hull, "crankcase", (x, 7.28, -.93), 1.85, 3.57, "case")
    disc(g, hull, "timing_cover", (x + 1.71, 7.29, -.93), 1.13, .58, "case_light")
    for end, angle in (("fore", -22.5), ("aft", 22.5)):
        pivot = (x, 7.66, -.93)
        box(f"{end}_cylinder_base", (-.86, 7.74, -1.79), (.86, 10.01, -.07),
            "case", axis="x", angle=angle, pivot=pivot)
        box(f"{end}_cylinder", (-1.39, 9.75, -2.16), (1.39, 12.8, .3),
            "fins", axis="x", angle=angle, pivot=pivot)
        box(f"{end}_head", (-1.17, 12.73, -2.0), (1.17, 13.24, .14),
            "steel", axis="x", angle=angle, pivot=pivot)

    # A broad, rounded nose and a shallow taper under the rider's saddle.
    box("tank_body", (-2.29, 12.88, -7.38), (2.29, 15.66, -.17), "body")
    box("tank_nose", (-1.77, 13.29, -8.55), (1.77, 15.82, -7.33), "body")
    box("tank_crown", (-1.68, 15.53, -7.62), (1.68, 16.3, -.33), "body")
    for sign, side in ((-1, "left"), (1, "right")):
        member(g, hull, f"tank_{side}_shoulder", (x + sign * 1.58, 16.2, -4.03),
               (x + sign * 2.26, 15.47, -4.03), 7.15, .22, "body", axis="z")
        member(g, hull, f"tank_{side}_nose_facet", (x + sign * 2.22, 14.47, -7.29),
               (x + sign * 1.68, 14.47, -8.49), 2.42, .26, "body", axis="y")
    member(g, hull, "tank_taper", (x, 14.86, -.76), (x, 13.05, 3.13), 3.57, 2.34, "body")
    box("tank_cap", (-.72, 16.28, -5.92), (.48, 16.72, -4.8), "case")

    member(g, hull, "saddle_stem", (x, 12.2, 3.45), (x, 14.42, 2.86), .68, .67, "steel")
    box("rider_saddle", (-2.38, 14.27, 2.06), (2.38, 15.11, 7.14), "leather")
    box("saddle_nose", (-1.15, 14.24, .38), (1.15, 15.06, 3.1),
        "leather", axis="x", angle=-8)
    box("saddle_crown", (-1.87, 14.99, 2.69), (1.87, 15.31, 6.69), "leather")
    box("pillion_rack", (-2.01, 12.48, 9.25), (2.01, 12.91, 16.79), "frame")
    box("pillion_saddle", (-1.89, 13.26, 9.75), (1.89, 14.26, 16.09), "leather")
    for side, off in (("left", -1.88), ("right", 1.88)):
        member(g, hull, f"{side}_rack_stay", (x + off, 5.63, 12.69),
               (x + off, 12.67, 15.57), .33, .33, "frame")
        box(f"{side}_pillion_spring", (off - .43, 12.85, 11.12),
            (off + .43, 13.35, 14.44), "spring")
        box(f"{side}_footboard", (off - .67, 4.32, -5.63), (off + .67, 4.78, .41), "step")

    member(g, hull, "exhaust_header", (x + 1.74, 9.38, -3.09), (x + 2.04, 4.07, -1.92),
           .61, .63, "steel")
    member(g, hull, "exhaust_pipe", (x + 2.12, 3.98, -2.13), (x + 2.12, 4.38, 9.97),
           .71, .64, "steel")
    member(g, hull, "silencer", (x + 2.18, 4.39, 9.07), (x + 2.18, 6.42, 17.76),
           1.0, 1.08, "steel")
    member(g, hull, "rear_fender_tail", (x, 8.04, 18.82), (x, 6.61, 20.42), 2.7, .44, "fender")
    box("rear_lamp_case", (-.73, 6.99, 19.47), (.73, 8.03, 20.83), "frame")
    box("rear_lamp_lens", (-.46, 7.17, 20.68), (.46, 7.87, 20.88), "tail_light")

    for side, off in (("left", -1.38), ("right", 1.38)):
        member(g, hull, f"{side}_fork", (x + off, 5.58, -12.88), (x + off, 17.23, -8.93),
               .69, .73, "frame")
        member(g, hull, f"{side}_spring_link", (x + off, 5.62, -13.1),
               (x + off, 14.1, -10.84), .33, .32, "frame")
        member(g, hull, f"{side}_spring", (x + off, 13.42, -11.02),
               (x + off, 16.65, -10.02), .79, .72, "spring")
        member(g, hull, f"{side}_front_fender_stay", (x + off, 5.66, -12.78),
               (x + off, 8.47, -18.96), .25, .23, "frame")
        member(g, hull, f"{side}_rear_fender_stay", (x + off, 5.64, 12.77),
               (x + off, 7.27, 19.15), .25, .24, "frame")
        member(g, hull, f"{side}_bar_riser", (x, 17.29, -9.04),
               (x + off * 2.55, 18.55, -9.04), .49, .5, "frame", axis="z")
        sign = 1 if off > 0 else -1
        member(g, hull, f"{side}_bar_sweep", (x + sign * 3.41, 18.55, -9.06),
               (x + sign * 5.69, 18.55, -7.3), .48, .48, "frame", axis="y")
        member(g, hull, f"{side}_grip", (x + sign * 5.55, 18.55, -7.41),
               (x + sign * 7.14, 18.55, -6.17), .65, .56, "grip", axis="y")

    box("upper_yoke", (-1.73, 16.88, -9.71), (1.73, 17.49, -8.42), "frame")
    box("lamp_mount", (-.71, 14.23, -11.1), (.71, 15.39, -9.4), "frame")
    disc(g, hull, "headlamp_shell", (x, 15.88, -11.26), 1.66, 2.04, "body", axis="z")
    disc(g, hull, "headlamp_bezel", (x, 15.88, -12.16), 1.57, .34, "case", axis="z")
    disc(g, hull, "headlamp_lens", (x, 15.88, -12.36), 1.34, .24, "lens", axis="z")

    band(g, hull, "front_fender", (x, 5.55, -13.22), 6.7, .4, 2.72, -71, 70, 7, "fender")
    member(g, hull, "front_fender_valance", (x, 7.92, -19.42), (x, 6.54, -20.73), 2.65, .41, "fender")
    band(g, hull, "rear_fender", REAR, 6.54, .42, 2.72, -67, 72, 7, "fender")
    box("star_plate", (-1.17, 11.49, -15.52), (1.17, 13.79, -15.25),
        "star", axis="x", angle=-13)


def sidecar(g):
    hull, x = "hull", TUB_X

    def box(name, start, end, material, **rotation):
        g.box(hull, name, (start[0] + x, *start[1:]), (end[0] + x, *end[1:]), material, **rotation)

    box("sidecar_floor", (-3.54, 4.63, -11.09), (3.54, 5.46, 13.83), "floor")
    for side, off in (("left", -4.42), ("right", 4.42)):
        sign = -1 if off < 0 else 1
        member(g, hull, f"sidecar_{side}_wall", (x + sign * 3.33, 5.14, .97),
               (x + off, 12.09, .97), 22.42, .53, "panel", axis="z")
        box(f"sidecar_{side}_rolled_edge", (off - .31, 11.81, -10.31), (off + .31, 12.27, 12.14), "edge")
        member(g, hull, f"sidecar_{side}_bow_cheek", (x + sign * 4.25, 10.62, -10.28),
               (x + sign * 2.78, 10.62, -16.33), 3.19, .51, "body", axis="y")
        member(g, hull, f"sidecar_{side}_bow_flare", (x + sign * 3.36, 5.22, -10.43),
               (x + sign * 3.36, 11.52, -14.13), 1.39, .59, "panel")
        member(g, hull, f"sidecar_{side}_tail_cheek", (x + sign * 4.24, 9.56, 11.91),
               (x + sign * 2.89, 9.56, 16.63), 4.45, .54, "panel", axis="y")
        member(g, hull, f"sidecar_{side}_tail_flare", (x + sign * 3.33, 5.42, 12.13),
               (x + sign * 3.33, 11.61, 15.49), 1.5, .62, "panel")

    member(g, hull, "sidecar_bow", (x, 5.38, -10.88), (x, 11.95, -16.58), 5.78, .63, "body")
    box("sidecar_foredeck", (-2.93, 11.88, -16.8), (2.93, 12.42, -5.71), "deck")
    box("sidecar_deck_shoulders", (-4.35, 11.91, -10.39), (4.35, 12.39, -5.58), "deck")
    # Flat deck facets close the chamfered ends while leaving the footwell open.
    for sign, side in ((-1, "left"), (1, "right")):
        member(g, hull, f"sidecar_{side}_foredeck_bevel", (x + sign * 3.55, 12.16, -9.58),
               (x + sign * 2.19, 12.16, -16.53), .51, 1.77, "deck", axis="y")
        member(g, hull, f"sidecar_{side}_aftdeck_bevel", (x + sign * 3.5, 11.93, 11.88),
               (x + sign * 2.46, 11.93, 16.85), .46, 1.75, "deck", axis="y")
    member(g, hull, "sidecar_dash_rail", (x - 4.29, 12.27, -5.69),
           (x + 4.29, 12.27, -5.69), .44, .59, "edge", axis="y")

    member(g, hull, "sidecar_tail", (x, 5.11, 13.61), (x, 11.57, 16.93), 5.95, .65, "panel")
    box("sidecar_rear_deck", (-3.1, 11.65, 10.74), (3.1, 12.19, 17.14), "deck")
    box("sidecar_rear_shoulders", (-4.27, 11.67, 10.61), (4.27, 12.17, 12.25), "deck")
    box("passenger_seat_base", (-3.38, 5.36, 3.56), (3.38, 7.86, 10.37), "floor")
    box("passenger_cushion", (-3.52, 7.62, 2.88), (3.52, 8.82, 10.17), "leather")
    box("passenger_backrest", (-3.73, 7.8, 9.32), (3.73, 13.29, 11.28),
        "leather", axis="x", angle=11)
    box("passenger_backrest_crown", (-2.84, 12.54, 9.82), (2.84, 13.68, 11.72),
        "leather", axis="x", angle=11)

    for i, z in enumerate((-6.18, 7.81), 1):
        member(g, hull, f"sidecar_crossmember_{i}", (x - 3.94, 4.74, z),
               (BIKE_X - .93, 4.69, z), .73, .73, "frame", axis="z")
    member(g, hull, "sidecar_axle_housing", (SIDE[0] + .63, SIDE[1], SIDE[2]),
           (BIKE_X - 1.44, 4.88, SIDE[2]), .84, .83, "steel", axis="z")
    box("sidecar_step", (4.11, 5.04, -3.77), (6.14, 5.61, 2.6), "step")
    band(g, hull, "sidecar_fender", SIDE, 6.47, .49, 2.98, -86, 85, 8, "fender")

    # The period mount and light machine gun are a stylized game prop.
    box("mount_foot", (-.87, 12.32, -10.17), (.87, 12.71, -8.52), "frame")
    box("mount_post", (-.4, 12.62, -9.8), (.4, 16.15, -8.98), "frame")
    member(g, hull, "mount_brace", (x, 12.56, -6.16), (x, 15.46, -9.31), .39, .39, "frame")
    box("mount_cradle", (-.72, 15.76, -10.47), (.72, 16.34, -8.52), "steel")
    box("mounted_receiver", (-.55, 16.04, -11.74), (.55, 17.05, -7.78), "steel")
    box("mounted_fore_end", (-.34, 16.29, -17.0), (.34, 16.88, -11.46), "steel")
    box("mounted_magazine", (-.33, 16.87, -10.7), (.33, 18.77, -9.57),
        "steel", axis="x", angle=-12)
    member(g, hull, "mounted_stock", (x, 16.74, -8.05), (x, 15.61, -4.21), .63, .98, "wood")


def build(g):
    g.bone("root")
    g.bone("hull")
    motorcycle(g)
    sidecar(g)
    wheel(g, "wheel_front", FRONT, 2.00)
    wheel(g, "wheel_rear", REAR, 2.00)
    wheel(g, "wheel_side", SIDE, 2.04)


PALETTE = {
    "body": (150, 137, 86), "panel": (141, 130, 81), "deck": (159, 146, 93),
    "edge": (159, 147, 96), "fender": (145, 135, 84), "frame": (127, 119, 76),
    "floor": (92, 85, 57), "step": (73, 70, 54), "rim": (137, 124, 79),
    "rubber": (49, 48, 42), "grip": (52, 49, 42), "hub": (120, 111, 72),
    "spoke": (131, 121, 87), "case": (134, 132, 115), "case_light": (160, 155, 133),
    "steel": (68, 68, 59), "spring": (89, 85, 66), "fins": (59, 59, 53),
    "leather": (116, 79, 51), "wood": (102, 72, 45),
    "lens": (212, 208, 180), "tail_light": (137, 54, 36), "star": (55, 54, 42),
}


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    color = PALETTE[material]
    shade = 7 if face == "up" else -5 if face == "down" else 0
    shade += rng.choice((-1, 0, 0, 0, 1))

    if material == "rubber":
        cy, cz = cube.pivot[1:]
        radius = hypot(y - cy, z - cz)
        if face in ("east", "west"):
            shade += 10 * (4.43 < radius < 4.7) + 5 * (4.92 < radius < 5.06)
        else:
            tread = int(atan2(z - cz, y - cy) * 21 + (u > .5) * .5)
            shade += 12 if tread % 2 and .2 < u < .8 else -5
    elif material == "fins":
        shade += 23 if int(v * 14) % 2 else -8
    elif material == "spring":
        shade += 16 if int(y * 4.5) % 2 else -12
    elif material == "panel" and face in ("east", "west"):
        shade -= 12 * (y < 6.4) + 12 * (abs(z - 10.25) < .22 and y > 6.3)
    elif material in ("body", "deck", "fender", "leather"):
        shade += 6 * (face != "down" and v < .18) - 10 * (face != "up" and v > .82)
        if cube.name == "sidecar_foredeck" and face == "up":
            shade -= 10 * (abs(z + 6.41) < .17)
    elif material in ("grip", "step"):
        shade += 11 * (int(u * 13) % 2)
    elif material == "lens" and face == "north":
        shade += (8 if y > cube.pivot[1] else -9) + (5 if int((x - BIKE_X) * 9) % 2 else 0)
    elif material == "star" and face in ("north", "south"):
        sx, sy = (u - .5) * 2.34, (.52 - v) * 2.30
        angle = (atan2(sx, sy) + pi / 5) % (2 * pi / 5) - pi / 5
        edge = 1.02 / (cos(angle) + 2.08 * abs(sin(angle)))
        if hypot(sx, sy) < edge:
            color = (220, 211, 180)

    return tuple(max(0, min(255, channel + shade)) for channel in color)
