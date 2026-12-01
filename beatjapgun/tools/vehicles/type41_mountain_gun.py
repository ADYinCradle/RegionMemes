"""Four-view game model of the Japanese Type 41 mountain gun.

Exterior envelope and axle height follow Auckland Museum W1104:
https://www.aucklandmuseum.com/collection/object/775459
The shield profile and carriage silhouette also follow wartime figure 215:
https://www.lonesentry.com/manuals/handbook-japanese-military/antitank-and-infantry-guns.html
"""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tan

SPEC = {
    "zh_cn": "四一式山炮",
    "en_us": "Type 41 Mountain Gun",
    "preview_subtitle": "75 MM / JAPANESE MOUNTAIN ARTILLERY",
    "texture_size": 256,
    "texels_per_unit": 2.6,
    "seed": 410075,
}

AXLE_Y = 7.36
WHEEL_X = 8.85
SHIELD_CENTER = (0, 12.2, -.72)
SHIELD_LEAN = 12


def octagonal_box(g, bone, name, center, radius, depth, material, axis):
    """Four intersecting bars give a flat-faced octagonal silhouette."""
    axial = "xyz".index(axis)
    wide, narrow = (axial + 1) % 3, (axial + 2) % 3
    for index, angle in enumerate((0, 45, 90, 135)):
        half = [0, 0, 0]
        half[axial] = depth / 2 - index * .008
        half[wide] = radius
        half[narrow] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{index + 1}", tuple(c - d for c, d in zip(center, half)),
              tuple(c + d for c, d in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def wheel(g, side, sign):
    bone = f"wheel_{side}"
    x = sign * WHEEL_X
    center = (x, AXLE_Y, 0)
    g.bone(bone, center, "hull")

    # One block per rim facet, with the steel tyre painted onto its outer edge.
    facet_half = AXLE_Y * tan(pi / 16)
    for i in range(16):
        width = .46 + i * .002
        g.box(bone, f"{side}_rim_{i + 1:02}", (x - width, 2 * AXLE_Y - .87, -facet_half),
              (x + width, 2 * AXLE_Y, facet_half), "rim", axis="x",
              angle=i * 22.5, pivot=center)

    for i in range(12):
        g.box(bone, f"{side}_spoke_{i + 1:02}", (x - .29, AXLE_Y + 1.02, -.31),
              (x + .29, AXLE_Y + 6.65, .31), "wood", axis="x",
              angle=15 + i * 30, pivot=center)

    octagonal_box(g, bone, f"{side}_nave", center, 1.53, 1.51, "wood", "x")
    octagonal_box(g, bone, f"{side}_hub", (x + sign * .72, AXLE_Y, 0),
                   .97, .50, "fittings", "x")
    g.box(bone, f"{side}_hub_cap", (x + sign * 1.01 - .14, AXLE_Y - .39, -.39),
          (x + sign * 1.01 + .14, AXLE_Y + .39, .39), "edge_metal", axis="x", angle=45)


def carriage(g):
    g.box("hull", "axle", (-9.15, 6.78, -.58), (9.15, 7.94, .58), "fittings")
    g.box("hull", "axle_saddle", (-2.62, 6.38, -1.26), (2.62, 8.80, 2.04), "carriage")
    g.box("hull", "cradle_seat", (-1.74, 8.70, -1.08), (1.74, 10.45, 2.43), "carriage")
    for side, sign in (("l", -1), ("r", 1)):
        xa, xb = sorted((sign * 1.47, sign * 2.07))
        g.box("hull", f"{side}_trunnion_cheek", (xa, 8.14, -.91),
              (xb, 12.55, 1.55), "carriage")
        g.box("hull", f"{side}_shield_stay", (xa, 8.94, -1.15),
              (xb, 9.50, 2.25), "fittings", axis="x", angle=-20)

    g.box("hull", "side_bracket", (-3.45, 9.40, 1.72), (-1.42, 10.13, 2.51), "fittings")
    g.box("hull", "sight_post", (-3.36, 9.98, 1.84), (-2.73, 15.44, 2.55), "carriage")
    g.box("hull", "sight_head", (-3.72, 15.22, 1.48), (-2.38, 15.84, 2.68), "fittings")


def barrel(g):
    g.bone("barrel", (0, 11.98, .32), "hull")
    g.box("barrel", "recoil_housing", (-1.46, 10.85, -11.08),
          (1.46, 12.97, 2.78), "carriage")
    g.box("barrel", "recoil_cover", (-1.51, 12.76, -10.89),
          (1.51, 13.16, 2.96), "olive_edge")
    g.box("barrel", "recoil_end_plate", (-1.54, 10.77, -11.26),
          (1.54, 13.10, -10.82), "fittings")
    g.box("barrel", "recoil_end_cap", (-.54, 11.36, -11.49),
          (.54, 12.43, -11.15), "edge_metal", axis="z", angle=45)
    octagonal_box(g, "barrel", "trunnion", (0, 11.98, .32), .71, 4.49, "fittings", "x")

    octagonal_box(g, "barrel", "forward_tube", (0, 14.78, -9.48), .83, 5.68, "tube", "z")
    octagonal_box(g, "barrel", "muzzle_lip", (0, 14.78, -12.27), .91, .26, "muzzle", "z")
    octagonal_box(g, "barrel", "reinforce", (0, 14.78, .54), 1.12, 14.39, "tube", "z")
    octagonal_box(g, "barrel", "reinforce_band", (0, 14.78, -6.58), 1.19, .66, "olive_edge", "z")
    g.box("barrel", "front_cradle_bridge", (-.72, 13.04, -7.19),
          (.72, 14.12, -5.87), "carriage")
    g.box("barrel", "breech_profile", (-1.14, 13.23, 5.99), (1.14, 15.76, 8.67), "carriage")
    g.box("barrel", "breech_latch", (1.03, 14.31, 6.67), (1.91, 14.89, 8.09), "fittings")


def shield(g):
    g.bone("shield", (0, 17.64, .57), "hull")

    def plate(name, x0, x1, y0, y1, material="shield", z0=-.91, z1=-.53):
        g.box("shield", name, (x0, y0, z0), (x1, y1, z1), material,
              axis="x", angle=SHIELD_LEAN, pivot=SHIELD_CENTER)

    # The open lower slot and rounded upper relief show around the cradle.
    for side, sign in (("l", -1), ("r", 1)):
        for detail, x0, x1, y0, y1 in (
            ("wing", 2.18, 7.53, 5.05, 18.72),
            ("shoulder", 2.18, 7.35, 18.72, 19.10),
            ("crown", 2.18, 7.04, 19.10, 19.32),
            ("relief_base", 1.82, 2.18, 14.40, 16.06),
            ("relief_haunch", 1.25, 1.82, 15.42, 16.06),
            ("relief_top", .65, 1.25, 15.78, 16.06),
        ):
            left, right = sorted((sign * x0, sign * x1))
            plate(f"{side}_{detail}", left, right, y0, y1)
    plate("shield_bridge", -2.18, 2.18, 16.06, 19.32)
    for i, y in enumerate((16.69, 18.46), 1):
        plate(f"shield_hinge_{i}", -.43, .43, y - .28, y + .28, "olive_edge", -1.04, -.41)


def trail(g):
    # The exporter currently accepts trail_* names for the single trail assembly.
    bone = "trail_main"
    g.bone(bone, (0, AXLE_Y, .45), "hull")
    g.box(bone, "trail_yoke", (-2.43, 5.63, .98), (2.43, 7.95, 4.15), "carriage")

    def sloped_box(name, x0, x1, start, end, thickness, material):
        y0, z0 = start
        y1, z1 = end
        y, z = (y0 + y1) / 2, (z0 + z1) / 2
        half = hypot(y1 - y0, z1 - z0) / 2
        g.box(bone, name, (x0, y - thickness / 2, z - half),
              (x1, y + thickness / 2, z + half), material,
              axis="x", angle=degrees(atan2(y0 - y1, z1 - z0)))

    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((sign * .99, sign * 2.19))
        sloped_box(f"{side}_trail_rail", x0, x1, (6.72, 3.12), (2.74, 32.75), 1.67, "carriage")
    g.box(bone, "trail_crosshead", (-2.27, 1.84, 31.08), (2.27, 3.61, 33.17), "fittings")
    sloped_box("trail_extension", -.77, .77, (2.62, 32.52), (1.99, 42.36), 1.27, "carriage")
    sloped_box("trail_spade", -2.16, 2.16, (2.64, 41.17), (.60, 43.80), .96, "fittings")
    g.box(bone, "trail_spade_edge", (-2.09, 0, 43.47), (2.09, .62, 44.08), "edge_metal")
    g.box(bone, "trail_eye_mount", (-1.25, 2.36, 40.29), (1.25, 3.11, 41.18), "fittings")
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((sign * .91, sign * 1.27))
        g.box(bone, f"{side}_trail_eye", (x0, 2.89, 40.31), (x1, 3.28, 43.36), "fittings")
    g.box(bone, "trail_eye_bow", (-1.11, 2.86, 43.24), (1.11, 3.25, 44.40), "fittings")


def build(g):
    g.bone("root")
    g.bone("hull")
    carriage(g)
    barrel(g)
    shield(g)
    trail(g)
    wheel(g, "l", -1)
    wheel(g, "r", 1)


PALETTE = {
    "shield": (146, 139, 91),
    "carriage": (124, 122, 82),
    "olive_edge": (153, 143, 98),
    "tube": (117, 115, 79),
    "muzzle": (153, 143, 101),
    "fittings": (100, 98, 72),
    "edge_metal": (144, 137, 105),
    "wood": (144, 118, 79),
    "rim": (136, 114, 78),
    "tyre": (83, 81, 65),
    "recess": (43, 42, 33),
}


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, _ = sample.point
    u, v = sample.u, sample.v
    material = cube.material
    color = PALETTE[material]
    shade = 4 if face == "up" else -8 if face == "down" else 0

    if material == "rim":
        if face == "up" or (face in ("east", "west") and v < .39):
            color = PALETTE["tyre"]
            shade += 12 * (v < .18) + rng.randint(-2, 2)
    elif material == "wood" and "spoke" in cube.name and face in ("east", "west"):
        shade += 8 * (u < .26) - 10 * (v > .93)
    elif material == "shield" and face in ("north", "south"):
        # Muted fastener heads and the centre seam, painted across the shield plates.
        if cube.name == "shield_bridge" and abs(x) < .20:
            shade -= 23
        for sx, sy in ((5.95, 7.10), (5.95, 11.16), (4.60, 14.08), (6.48, 17.44)):
            bolt = hypot(abs(x) - sx, y - sy)
            if bolt < .27:
                shade += 16 if y > sy else -20
        if y < 6.5 and abs(x) > 6.3 and rng.random() < .13:
            shade += 11
    elif material == "muzzle" and face == "north":
        if hypot(x, y - 14.78) < .58:
            color = PALETTE["recess"]
    elif cube.name == "recoil_housing" and face in ("east", "west"):
        shade -= 13 * (v > .70)
    elif "trail_rail" in cube.name and face in ("east", "west"):
        shade -= 11 * (v > .64)

    return tuple(channel + shade for channel in color)
