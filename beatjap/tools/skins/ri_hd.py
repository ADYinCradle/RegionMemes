"""Japanese 128px details, drawn in the shared soldier UV coordinates."""

SIDES = ("right", "front", "left", "back")
LIMBS = ("right", "left")
CLEAR = (0, 0, 0, 0)
BRASS = "d5b478"
STAR = ("..#..", "..#..", "#####", ".###.", ".#.#.")

# A vertical inscription keeps both characters on the same visible sleeve face.
KENPEI = (
    "...#....",
    "#######.",
    "#.....#.",
    "..###...",
    ".#####..",
    ".#.#.#..",
    ".#####..",
    "#..#..#.",
    "#..##.#.",
    "........",
    "..###...",
    ".##..#..",
    ".#...#..",
    ".#####..",
    ".#...#..",
    "#######.",
    "..#..#..",
    ".#....#.",
)


def cap_star(panel, hd, y=0, gold="e1c284"):
    panel.bitmap(3, y + 0.25, STAR, hd.shade("59482f"))
    panel.bitmap(3, y, STAR, hd.shade(gold))


def service_cap(hat, color, hd, *, piping="a35744", band="803e33"):
    shade = hd.shade
    hat["top"].fabric(color)
    hat["top"].line(((1, 2.25), (2.25, 1.5), (5.75, 1.5), (7, 2.25)),
                    shade(color, 9))
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), CLEAR)
        panel.fabric(color, stop=2.5)
        panel.rect((0, 1, 8, 1.5), shade(piping, panel.tone))
        panel.rect((0, 1.5, 8, 2.75), shade(band, panel.tone))
        panel.rect((0, 2.5, 8, 3), shade("41342a", panel.tone))
    front = hat["front"]
    front.polygon(((0, 2.75), (8, 2.75), (7.75, 3.45), (0.25, 3.45)),
                  shade("342c27"))
    front.line(((0.75, 3), (7.25, 3)), shade("654c38"))
    for x in (0.75, 7.25):
        hd.button(front, x, 2.5, "a78756", 0.22)
    cap_star(front, hd)


def steel_helmet(parts, spec, hd, *, chinstrap=True):
    shade = hd.shade
    hd.paint_head(parts["head"], spec.skin, spec.hair, "stern")
    hat = parts["hat"]
    hat["top"].fabric(spec.cap)
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), CLEAR)
        edge = 3.25 if side == "front" else 4
        panel.fabric(spec.cap, stop=edge)
        panel.line(((0.5, 1.35), (2, 0.6), (5.5, 0.6), (7.45, 1.3)),
                   shade(spec.cap, panel.tone + 15), 0.45)
        panel.rect((0, edge - 0.5, 8, edge), shade(spec.cap, panel.tone - 24))
        if side in ("left", "right"):
            panel.rect((3.75, 2.85, 4.25, 3.35), shade(spec.cap, panel.tone - 19))
            if chinstrap:
                corner = 0 if side == "left" else 8
                hd.strap(parts["head"][side], ((4, 3.65), (3.8, 4.75), (corner, 7.08)),
                         "634b3a", 0.33)
    if chinstrap:
        hd.strap(parts["head"]["front"], ((0, 7.08), (1.25, 7.55), (6.75, 7.55), (8, 7.08)),
                 "634b3a", 0.33)
    cap_star(hat["front"], hd, 0.5, "c6a363")


def rank_tabs(front, hd, stars, *, stripes=(), general=False):
    # Type 98 tabs: NCO braid, the one-star shōi (Japanese museum item 286290),
    # and early colonel's three silver stars (AWM REL29275).
    shade = hd.shade
    ground = "9b763f" if general else "9e4637"
    for direction, edge in ((1, 0), (-1, 8)):
        def at(x):
            return edge + direction * x

        front.polygon(tuple((at(x), y) for x, y in
                            ((0.72, 0.14), (3.35, 0.27), (3.56, 1.67), (0.87, 1.47))),
                      shade(ground, -29))
        front.polygon(tuple((at(x), y) for x, y in
                            ((0.85, 0.16), (3.25, 0.32), (3.36, 1.43), (0.99, 1.3))),
                      shade(ground))
        for y in stripes:
            front.line(((at(0.98), y), (at(3.25), y + 0.14)), shade("ba8a53"), 0.25)
        metal = "f6d291" if stars < 3 and not general else "f2dfac"
        if stars == 1:
            hd.radial_mark(front, at(2.22), 0.85, 5, 0.66, 0.27, metal)
        else:
            # Place each highlight on its own HD pixel so the stars stay separate.
            relief = "a58655" if general else "b97954"
            for x in ((1.25, 2.25, 3.25) if stars == 3 else (1.75, 2.75)):
                center = at(x)
                hd.radial_mark(front, center, 0.75, 5, 0.46, 0.24, relief)
                front.rect((center - 0.25, 0.5, center + 0.25, 1), shade(metal))


def sword_belt(body, leg, hd, leather="66513b", lacquer="504139"):
    shade = hd.shade
    for side, x in (("front", 7), ("left", 1), ("back", 0.75)):
        panel = body[side]
        hd.strap(panel, ((x, 8.1), (x + 0.3, 9.65), (x + 0.44, 11.9)), leather, 0.4)
        panel.rect((x, 9.25, x + 0.74, 9.75), shade(BRASS, panel.tone))
    front = body["front"]
    front.rect((6.75, 9.6, 7.45, 11.3), shade("6d5c46"))
    front.line(((6.75, 10.15), (7.43, 10.73)), shade("a18a63"))
    front.rect((6.5, 11.15, 7.75, 11.55), shade(BRASS))
    for side, x, tip in (("front", 3.1, 3.7), ("left", 0.75, 2.8), ("back", 0.7, 0.28)):
        panel = leg[side]
        panel.polygon(((x - 0.55, 0), (x + 0.55, 0), (tip + 0.38, 7.2),
                       (tip, 7.78), (tip - 0.35, 7.35)), shade(lacquer, panel.tone - 22))
        panel.line(((x, 0.1), (tip, 7.35)), shade(lacquer, panel.tone + 18), 0.5)
        for y in (0.7, 6.8):
            center = x + (tip - x) * y / 7.35
            panel.line(((center - 0.35, y), (center + 0.35, y)), shade(BRASS, panel.tone - 16), 0.38)


def sergeant(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "392a22", "stern")
    body = parts["body"]
    front = body["front"]
    rank_tabs(front, hd, 2, stripes=(0.72,))
    # A short exposed fold of the senninbari at the tunic opening (AWM C149279).
    front.polygon(((4.6, 8.74), (7.7, 8.74), (7.7, 9.7), (5.35, 10.05), (4.6, 9.57)),
                  hd.shade("dbca9e"))
    front.bitmap(5, 9, ("#.#.#", ".#.#."), hd.shade("8b4939"))
    front.line(((4.8, 9.65), (5.4, 10.0), (7.6, 9.65)), hd.shade("ab9270"))
    hd.ammo_pouch(front, 0.2, 7.45, 2.65, 3.75, "795738")
    hd.ammo_pouch(body["back"], 5, 7.45, 2.75, 3.7, "69533b")
    hd.grenade(body["right"], 2.1, 7.55)


def lieutenant(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "3e3127")
    body = parts["body"]
    rank_tabs(body["front"], hd, 1, stripes=(0.72,))
    hd.binoculars(body["front"], 4.25, 4.15)
    sword_belt(body, parts["left_leg"], hd)


def colonel(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "38322b", "stern")
    service_cap(parts["hat"], spec.cap, hd)
    body = parts["body"]
    rank_tabs(body["front"], hd, 3, stripes=(0.25, 0.77, 1.28))
    hd.map_case(body, "80583e")
    sword_belt(body, parts["left_leg"], hd, "71513a", "664b36")


def general(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, spec.hair)
    face = parts["head"]["front"]
    for x in (1, 5):
        face.rect((x, 3, x + 2, 3.5), hd.shade("655749"))
        face.rect((x + 0.5, 2.75, x + 1.5, 3), hd.shade("75675a"))
    service_cap(parts["hat"], spec.cap, hd, piping="c5a261", band="833e32")
    body = parts["body"]
    front = body["front"]
    rank_tabs(front, hd, 2, general=True)
    front.rect((5, 1.92, 7.5, 2.61), hd.shade("534532"))
    for x, color in ((5, "914d41"), (5.83, "bba574"), (6.67, "6b8478")):
        front.rect((x, 2, x + 0.75, 2.5), hd.shade(color))
    hd.buckle(front, 7.25, "bc9c62")
    hd.ammo_pouch(body["back"], 5.2, 7.6, 2.45, 3.35, "594536", "a58d62")


def machine_gunner(parts, spec, hd):
    steel_helmet(parts, spec, hd)
    body = parts["body"]
    front, back = body["front"], body["back"]
    for x in (0.72, 7.28):
        hd.strap(body["top"], ((x, 0), (x, 4)), "857354", 0.7)
        hd.strap(front, ((x, 0), (x, 2.7), (x + (4 - x) / 5, 7)), "857354", 0.7)
        hd.strap(back, ((x, 0), (x + (4 - x) / 4, 4.3)), "857354", 0.7)
    for x in (0.18, 5.03):
        hd.ammo_pouch(front, x, 6.35, 2.78, 4.5, "695d42", "9a8661")
        front.line(((x + 0.53, 8.55), (x + 0.53, 10.25), (x + 2.26, 10.25)),
                   hd.shade("93815e"))
    hd.ammo_pouch(back, 0.85, 3, 6.3, 6.8, "766949", "b39a6d")
    for x in (2.2, 5.8):
        hd.strap(back, ((x, 3.25), (x, 8.7)), "726044", 0.55)
        hd.button(back, x, 6.5, "a99060", 0.28)


def gas_soldier(parts, spec, hd):
    shade = hd.shade
    steel_helmet(parts, spec, hd, chinstrap=False)
    hat = parts["hat"]
    for side in ("left", "right", "back"):
        panel = hat[side]
        panel.rect((0, 4.65, 8, 5.4), shade("48463a", panel.tone))
        panel.line(((0, 4.72), (8, 4.72)), shade("77725a", panel.tone))
    mask = hat["front"]
    mask.polygon(((0, 4.65), (1.1, 3.35), (6.85, 3.35), (8, 4.65),
                  (6.6, 6.05), (5.05, 7.7), (2.95, 7.7), (1.4, 6.05)),
                 shade("37372c"))
    mask.polygon(((0.55, 4.65), (1.5, 3.58), (6.55, 3.58), (7.4, 4.65),
                  (5.9, 6.1), (4.95, 7.15), (3.05, 7.15), (2.1, 6.1)),
                 shade("615b46"))
    for x in (2.1, 5.9):
        mask.dot(x, 4.75, 1.21, shade("383b31"))
        mask.dot(x, 4.75, 0.94, shade("9b9c79"))
        mask.dot(x, 4.75, 0.7, shade("535f53"))
        mask.rect((x - 0.45, 4.26, x + 0.17, 4.62), shade("b4bfaa"))
    mask.rect((3.35, 6.52, 4.65, 8), shade("353930"))
    mask.rect((3.35, 6.78, 4.65, 7.12), shade("929078"))

    body = parts["body"]
    front = body["front"]
    hd.shoulder_strap(body, 6.82, 1.2, 8.2, "767053", 0.48)
    hd.ammo_pouch(body["back"], 0.32, 6.6, 3.2, 4.25, "767054")
    tube = ((4, 0), (4.25, 2.65), (5.05, 4.65), (5.95, 5.55), (6, 7.05))
    front.line(tube, shade("383b31"), 1.16)
    front.line(tuple((x - 0.22, y) for x, y in tube), shade("72735d"), 0.45)
    for x, y in ((4.1, 1), (4.15, 2), (4.4, 3), (4.8, 4), (5.3, 4.9), (5.9, 6)):
        front.line(((x - 0.48, y + 0.12), (x + 0.42, y - 0.18)), shade("41453a"), 0.32)
    front.polygon(((5.05, 6.67), (7.02, 6.67), (7.55, 7.38), (7.55, 10.16),
                   (7.02, 10.66), (5.09, 10.66), (4.65, 10.16), (4.65, 7.38)),
                  shade("373d32"))
    front.rect((5.05, 7.38, 7.17, 10.2), shade("73765b"))
    front.rect((5.05, 7.45, 5.55, 10.05), shade("9c9b7e"))
    front.rect((4.7, 7.4, 7.5, 7.84), shade("b0a587"))
    front.rect((4.8, 9.75, 7.4, 10.14), shade("444b3d"))
    front.rect((6.05, 8.25, 6.93, 8.88), shade("b4ac85"))
    for limb in LIMBS:
        arm = parts[f"{limb}_arm"]
        arm["bottom"].fill("44483c")
        for side in SIDES:
            hand = arm[side]
            hand.fabric("474b3e", start=8.4)
            hand.rect((0, 8.42, 4, 8.88), shade("6a6d58", hand.tone))
            hand.line(((0.6, 10.55), (1.4, 10.15), (2.8, 10.2)),
                      shade("686b56", hand.tone), 0.36)


def leafy_sprig(panel, x, y, direction, hd):
    shade = hd.shade
    tone = panel.tone
    panel.line(((x, y + 1.65), (x + 0.35 * direction, y + 0.6),
                (x + 1.4 * direction, y - 0.95)), shade("52452e", tone), 0.42)
    for dx, dy, tip_x, tip_y, width, color in (
        (0.65, 0.15, 1.88, -1.3, 0.44, "788453"),
        (0.45, 0.52, -0.41, -0.83, 0.49, "687546"),
        (0.23, 0.95, 1.87, 0.28, 0.46, "8a8858"),
        (0.02, 1.28, -1.05, 0.38, 0.38, "58643e"),
    ):
        mid = (dx + tip_x) / 2
        middle = (dy + tip_y) / 2
        panel.polygon(((x + dx * direction, y + dy), (x + (mid - width) * direction, y + middle),
                       (x + tip_x * direction, y + tip_y),
                       (x + (mid + width) * direction, y + middle + 0.28)),
                      shade(color, tone))


def sniper(parts, spec, hd):
    steel_helmet(parts, spec, hd)
    body = parts["body"]
    hd.shoulder_strap(body, 0.66, 5.9, 9.4, "696548", 0.57)
    hd.ammo_pouch(body["front"], 5.3, 8.4, 2.3, 2.75, "66543b")
    hd.ammo_pouch(body["back"], 4.78, 7.35, 2.8, 3.52, "645e43")
    for part, side, sprigs in (
        ("hat", "front", ((0.9, 1.6, 1), (7.15, 2.05, -1))),
        ("hat", "back", ((1.35, 1.45, 1), (4.3, 2.1, 1), (7.25, 1.65, -1))),
        ("hat", "top", ((1.5, 2.05, 1), (5.3, 4, -1), (3.6, 6.45, 1))),
        ("hat", "left", ((1.4, 2.45, 1), (6.5, 1.65, -1))),
        ("hat", "right", ((4.6, 1.95, 1),)),
        ("body", "front", ((0.45, 4.05, 1),)),
        ("body", "back", ((0.9, 2.4, 1), (2.11, 4.1, 1), (6.95, 3.25, -1))),
        ("right_arm", "front", ((1.15, 2.2, 1),)),
        ("right_arm", "back", ((2.4, 2.0, -1),)),
        ("left_arm", "front", ((2.6, 2.5, -1),)),
        ("left_arm", "left", ((1.4, 2.9, 1),)),
    ):
        for x, y, direction in sprigs:
            leafy_sprig(parts[part][side], x, y, direction, hd)


def kempeitai(parts, spec, hd):
    shade = hd.shade
    hd.paint_head(parts["head"], spec.skin, "292421", "stern")
    service_cap(parts["hat"], spec.cap, hd, band="713d34")
    body = parts["body"]
    rank_tabs(body["front"], hd, 2, stripes=(0.72,))
    hd.ammo_pouch(body["back"], 5.05, 7.4, 2.68, 3.65, "5e4735")
    hd.paint_stock_holster(body, parts["right_leg"])
    sleeve = parts["left_sleeve"]
    for side in SIDES:
        panel = sleeve[side]
        panel.rect((0, 0, 4, 12), CLEAR)
        if side == "left":
            panel.fill("d8cdb0", 1, 11)
            panel.rect((0, 1, 4, 1.5), shade("e2d5b8"))
            panel.bitmap(0, 1.5, KENPEI, shade("8c3c33"))
            panel.rect((0, 10.5, 4, 11), shade("a99a7d"))
        else:
            panel.fill("d8cdb0", 2.5, 8)
            panel.rect((0, 2.5, 4, 3), shade("e2d5b8", panel.tone))
            panel.rect((0, 7.5, 4, 8), shade("a99a7d", panel.tone))


def fedora(hat, color, hd):
    shade = hd.shade
    top = hat["top"]
    top.fabric(color)
    top.polygon(((2.3, 0.55), (5.75, 0.55), (6.5, 4.5), (5, 7),
                 (3.15, 7), (1.55, 4.5)), shade(color, -11))
    top.line(((3.35, 1.25), (3.1, 4.15), (3.5, 6.5)), shade(color, 8), 0.5)
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), CLEAR)
        panel.fabric(color, stop=3)
        panel.rect((0, 1.85, 8, 2.66), shade("302c2a", panel.tone))
        panel.rect((0, 2.66, 8, 3.33), shade(color, panel.tone + 13))
        panel.rect((0, 3.17, 8, 3.6), shade("2c2927", panel.tone))
        panel.line(((0.54, 0.5), (2.2, 0.4), (3.3, 1.1)), shade(color, panel.tone + 14), 0.45)
    hat["left"].rect((0.65, 1.86, 2.15, 2.58), hd.shade("5b5248"))


def tokko(parts, spec, hd):
    shade = hd.shade
    coat = spec.cloth
    body = parts["body"]
    hd.paint_head(parts["head"], spec.skin, "342d29", "stern")
    fedora(parts["hat"], spec.cap, hd)
    for panel in body.values():
        panel.fabric(coat)
    front = body["front"]
    front.polygon(((2.27, 0), (5.72, 0), (4.82, 2.56), (4, 4.42), (3.1, 2.45)),
                  shade("cec2ac"))
    front.polygon(((3.56, 0.48), (4.38, 0.48), (4.17, 1.15), (4.36, 3.75),
                   (4, 4.37), (3.69, 3.72), (3.87, 1.15)), shade("474340"))
    for direction, edge in ((1, 0), (-1, 8)):
        lapel = ((0.45, 0.25), (1.92, 0), (3.76, 4.42), (1, 2.86), (1.76, 2.03), (0.73, 1.71))
        front.polygon(tuple((edge + direction * x, y) for x, y in lapel), shade(coat, 16))
        front.line(tuple((edge + direction * x, y) for x, y in lapel[2:5]), shade(coat, -13))
        x = edge + direction * 2.32
        for y in (5.45, 6.75, 9.75, 11):
            hd.button(front, x, y, "51463b", 0.24)
        front.line(((edge + direction * 0.68, 8.6), (edge + direction * 1.64, 9.5)),
                   shade(coat, -21), 0.38)
    front.line(((4.45, 4.2), (4.45, 12)), shade(coat, -17))
    back = body["back"]
    back.polygon(((0, 0), (8, 0), (8, 3.25), (4, 3.85), (0, 3.25)), shade(coat, 1))
    back.line(((0, 3.25), (4, 3.85), (8, 3.25)), shade(coat, -21))
    back.line(((4.15, 4), (4.15, 12)), shade(coat, -19))
    for side in SIDES:
        panel = body[side]
        panel.rect((0, 7.35, panel.width, 8.25), shade(coat, panel.tone - 18))
        panel.rect((0, 7.35, panel.width, 7.61), shade(coat, panel.tone + 10))
    hd.buckle(front, 7.0, "8c785e")
    for limb in LIMBS:
        for side in SIDES:
            panel = parts[f"{limb}_leg"][side]
            panel.fabric(coat, stop=4.35)
            panel.rect((0, 4.0, 4, 4.5), shade(coat, panel.tone - 19))
            if side in ("front", "back"):
                near = 0 if (limb == "left") == (side == "front") else 4
                panel.line(((near, 0), (near + (0.65 if near == 0 else -0.65), 4.1)),
                           shade(coat, panel.tone - 23), 0.5)


def dog_handler(parts, spec, hd):
    shade = hd.shade
    body = parts["body"]
    front, back = body["front"], body["back"]
    hd.ammo_pouch(front, 0.24, 7.7, 2.65, 3.45, "776046")
    rope = ((0, 2.45), (1.4, 3.6), (3.55, 4.65), (5.6, 6.15), (6.3, 7.95))
    hd.strap(front, rope, "b48d5b", 0.65)
    for x, y in ((1.35, 3.55), (2.15, 3.99), (3.0, 4.4), (3.8, 4.83), (4.6, 5.43), (5.4, 6.03)):
        front.line(((x - 0.19, y + 0.27), (x + 0.14, y - 0.25)), shade("72583c"))
    front.dot(6.3, 8.28, 0.43, shade("c1ac7d"))
    front.dot(6.3, 8.28, 0.17, shade("645543"))
    front.line(((6.32, 8.58), (6.58, 9.54), (6.3, 10.08), (5.83, 9.77), (6, 9.34)),
               shade("c1ac7d"), 0.45)
    hd.strap(body["right"], ((4, 2.45), (2, 2.0), (0, 2.1)), "aa8457", 0.68)
    hd.strap(back, ((8, 2.1), (6.2, 2.72), (4.65, 4.03)), "aa8457", 0.68)
    for inset in (0, 0.78, 1.56):
        x0, y0, x1, y1 = 0.73 + inset, 3.35 + inset, 6.22 - inset, 9.87 - inset
        box = (*back.xy(x0, y0), *back.xy(x1, y1))
        back.draw.ellipse(box, outline=shade("5e4c33"), width=4)
        box = (*back.xy(x0 + 0.12, y0), *back.xy(x1 + 0.12, y1))
        back.draw.ellipse(box, outline=shade("b99664"), width=2)
    hd.strap(back, ((3.48, 9.68), (4.51, 10.56), (5.28, 10.1)), "ae8754", 0.6)


def miku_head(parts, spec, hd):
    shade = hd.shade
    head, hat = parts["head"], parts["hat"]
    hd.paint_head(head, spec.skin, spec.hair)
    service_cap(hat, spec.cap, hd, piping="bd9a62", band="964936")
    face = head["front"]
    face.fill(spec.skin, 3, 7)
    face.polygon(((0, 2.65), (8, 2.65), (8, 4.2), (6.6, 3.7), (5.6, 3.14),
                  (4.18, 3.7), (3, 3.2), (1.65, 3.64), (0, 4.35)), shade(spec.hair))
    face.polygon(((0, 3.25), (2.0, 3.25), (1.0, 3.85), (0.5, 4.5), (0, 4.75)), shade("3f9b84"))
    face.polygon(((5.57, 3.25), (8, 3.25), (8, 4.8), (7.5, 4.45), (6.85, 3.79)), shade("3b917c"))
    for x in (1, 5):
        face.rect((x + 0.5, 3.5, x + 1.5, 4), shade("397062"))
        face.rect((x, 4, x + 2.5, 4.5), shade("314d42"))
        face.rect((x, 4.5, x + 2.5, 5.5), shade("f6dec1"))
        face.rect((x + 1, 4.5, x + 2.5, 5.5), shade("326958"))
        face.rect((x + 1, 5, x + 2.5, 5.5), shade("52a38a"))
        face.rect((x + 1, 4.5, x + 1.5, 5), shade("f5e5c7"))
    face.rect((3.5, 6, 4.5, 6.5), shade("9a534a"))
    face.rect((0, 3.5, 0.5, 6), shade("3a9380"))
    face.rect((7.5, 3.5, 8, 6), shade("3a9380"))

    for side, origin, direction in (("right", 0, 1), ("left", 8, -1)):
        panel = head[side]
        tail = hat[side]
        outline = ((0, 3), (2.1, 3), (3.35, 4.2), (2.8, 5.8), (1.75, 6.7),
                   (1.5, 8), (0, 8))
        tail.polygon(tuple((origin + direction * x, y) for x, y in outline), shade("236658", tail.tone))
        lock = ((0, 3.72), (1.62, 3.58), (2.7, 4.25), (2.32, 5.7), (0.9, 6.8), (0, 7.65))
        tail.polygon(tuple((origin + direction * x, y) for x, y in lock), shade("4b9f86", tail.tone))
        tail.line(tuple((origin + direction * x, y) for x, y in ((0.25, 4.35), (1.75, 4.2), (2.3, 4.55))),
                  shade("833f40"), 0.65)
        panel.fill(spec.hair, start=3, stop=4.6)
        fringe_x = 6.2 if side == "right" else 0
        panel.rect((fringe_x, 3.5, fringe_x + 1.8, 5.15), shade(spec.hair, panel.tone))

    head["back"].fill("286d60", start=3, stop=7.1)
    back = hat["back"]
    for edge, direction in ((0, 1), (8, -1)):
        lock = ((0, 3.0), (2.52, 3.1), (2.75, 4.75), (2.34, 6.1),
                (2.55, 8), (0.6, 8), (0, 6.7))
        back.polygon(tuple((edge + direction * x, y) for x, y in lock), shade("236658"))
        shine = ((0.12, 3.65), (1.8, 3.48), (2.18, 4.55), (1.68, 6.15), (1.97, 8),
                 (1.02, 8), (0.58, 6.13))
        back.polygon(tuple((edge + direction * x, y) for x, y in shine), shade("4da893"))
        back.line(tuple((edge + direction * x, y) for x, y in ((0.06, 4.1), (1.38, 3.85), (2.42, 4.06))),
                  shade("963f44"), 0.65)


def miku_uniform(parts, spec, hd):
    shade = hd.shade
    maroon, cape, lining = "753737", "a74943", "c15d4f"
    skirt = spec.trousers
    body, jacket = parts["body"], parts["jacket"]
    front = body["front"]
    front.fabric(spec.cloth)
    front.rect((3.5, 0, 4.5, 7.35), shade(spec.cloth, 9))
    front.line(((3.5, 0), (3.5, 7.3)), shade(spec.cloth, -17))
    for x, y in ((3.95, 2.8), (3.95, 4.65), (3.95, 6.16)):
        hd.button(front, x, y, BRASS, 0.28)
    for x in (0.85, 5.06):
        hd.pocket(front, x, 3.18, 1.95, 2.27, spec.cloth, BRASS)
    front.polygon(((1.6, 0), (6.5, 0), (6.23, 1.03), (4, 1.58), (1.75, 1.13)), shade(maroon))
    front.line(((1.6, 0.17), (3.88, 0.66), (6.5, 0.16)), shade("deba79"), 0.33)
    front.line(((4, 0.45), (4, 1.58)), shade("472d2b"), 0.4)

    for side in SIDES:
        panel = body[side]
        panel.rect((0, 7.18, panel.width, 8.37), shade(maroon, panel.tone))
        panel.rect((0, 8, panel.width, 8.37), shade("b57953", panel.tone))
        panel.fill(skirt, start=8.38)
        panel.rect((0, 8.38, panel.width, 9), shade(skirt, panel.tone + 13))
        for x in range(1, int(panel.width), 2):
            panel.line(((x + 0.1, 9), (x + 0.35, 12)), shade(skirt, panel.tone - 19), 0.52)
    hd.buckle(front, 7.0, BRASS)

    for limb in LIMBS:
        arm = parts[f"{limb}_arm"]
        leg = parts[f"{limb}_leg"]
        for side in SIDES:
            sleeve, panel = arm[side], leg[side]
            sleeve.rect((0, 8.78, 4, 9.7), shade(maroon, sleeve.tone))
            sleeve.rect((0, 9.65, 4, 10.08), shade("dfc9a4", sleeve.tone))
            sleeve.line(((0, 8.88), (4, 8.88)), shade("bc8b56", sleeve.tone))
            if side in ("front", "back"):
                hd.button(sleeve, 2.9, 9.24, BRASS, 0.22)
            panel.fill(spec.skin)
            hd.paint_boot(panel, side, spec.shoes, start=5.55)
            panel.rect((0, 5.65, 4, 6.15), shade("845342", panel.tone))
            panel.fabric(skirt, stop=3.45)
            for x in (1.23, 2.88):
                panel.polygon(((x, 0), (x + 0.52, 0), (x + 0.73, 3.31),
                               (x + 0.08, 3.31)), shade(skirt, panel.tone + 15))
            panel.rect((0, 2.8, 4, 3.2), shade("aa5947", panel.tone))
            panel.rect((0, 3.2, 4, 3.5), shade("513830", panel.tone))

    for side, edge in (("right", 0), ("left", 4)):
        fall = jacket[side]
        direction = 1 if edge == 0 else -1
        hem = ((0, 0), (2.3, 0), (1.75, 3), (1.35, 7), (0.74, 11), (0, 11.8))
        fall.polygon(tuple((edge + direction * x, y) for x, y in hem), shade(cape, fall.tone))
        fall.line(tuple((edge + direction * x, y) for x, y in hem[1:-1]),
                  shade(maroon, fall.tone), 0.5)
    mantle = jacket["front"]
    for edge, direction in ((0, 1), (8, -1)):
        corner = ((0, 0), (1.77, 0), (2.3, 1.21), (1.43, 1.62), (0, 3))
        mantle.polygon(tuple((edge + direction * x, y) for x, y in corner), shade(cape))
        mantle.line(tuple((edge + direction * x, y) for x, y in corner[2:]),
                    shade(lining), 0.44)
        hd.button(mantle, edge + 1.55 * direction, 1.15, BRASS, 0.28)
    mantle.line(((1.55, 1.22), (2.55, 1.92), (5.4, 1.92), (6.45, 1.22)),
                shade("d2a063"), 0.34)
    jacket["top"].fabric(cape)
    back = jacket["back"]
    back.fabric(cape)
    back.polygon(((0, 4.25), (1.33, 7.9), (1.8, 12), (0, 12)), shade(maroon))
    back.polygon(((7.7, 3.4), (8, 4.08), (8, 12), (6.46, 12)), shade(maroon))
    back.polygon(((3.7, 2.8), (4.3, 4.8), (4.64, 12), (3.25, 12)), shade(lining))
    back.rect((0, 11.45, 8, 12), shade(maroon))
    back.line(((0, 11.2), (3.15, 11.45), (5.2, 11.45), (8, 11.14)), shade(lining), 0.4)

    # Align the twin locks with the nape, then taper them below the raised waist.
    for edge, direction, end in ((0, 1, 11.85), (8, -1, 11.35)):
        outline = ((0.55, 0), (2.58, 0), (2.79, 2.88), (3.18, 5.24),
                   (2.86, 7.72), (2.25, 9.52), (2.31, end - 0.74), (1.56, end),
                   (0.75, end - 1.03), (0.62, 9.02), (1.06, 6.85), (0.62, 4.42))
        back.polygon(tuple((edge + direction * x, y) for x, y in outline), shade("215b53"))
        lock = ((0.91, 0), (1.95, 0), (2.14, 2.98), (2.55, 5.25), (2.4, 7.12),
                (1.69, 9.6), (1.56, end - 0.47), (1.02, end - 1.15), (1.05, 8.8),
                (1.53, 6.47), (1.13, 4.17))
        back.polygon(tuple((edge + direction * x, y) for x, y in lock), shade("4da893"))
        back.line(tuple((edge + direction * x, y) for x, y in
                        ((1.0, 0), (1.35, 2.9), (1.9, 5.3), (1.66, 7.4))),
                  shade("77bd9f"), 0.35)


def miku(parts, spec, hd):
    miku_head(parts, spec, hd)
    miku_uniform(parts, spec, hd)


HD = {
    "ri_sergeant": sergeant,
    "ri_lieutenant": lieutenant,
    "ri_colonel": colonel,
    "ri_general": general,
    "ri_machine_gunner": machine_gunner,
    "ri_gas_soldier": gas_soldier,
    "ri_sniper": sniper,
    "ri_kempeitai": kempeitai,
    "ri_tokko": tokko,
    "ri_dog_handler": dog_handler,
    "ri_miku": miku,
}
