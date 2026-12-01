"""Nationalist 128px skins in the Central Army infantry sample's style."""

from dataclasses import replace


SIDES = ("right", "front", "left", "back")
CLEAR = (0, 0, 0, 0)
SUN_BLUE = "35577e"
SUN_WHITE = "f6f0d9"

# One 128px pixel per cell. Keep both characters on the outside sleeve face.
MP_INSCRIPTION = (
    "...#....",
    ".######.",
    ".#....#.",
    "..####..",
    "..#.#...",
    ".######.",
    "...#.#..",
    "..#..##.",
    "........",
    "....##..",
    "..##....",
    "..#.....",
    "..####..",
    "..#..#..",
    ".######.",
    "..#..#..",
    ".#....#.",
)


def portrait(parts, spec, hd, *, skin, hair, brow="neutral"):
    hd.paint_head(parts["head"], skin, hair, brow)
    for limb in ("right", "left"):
        hd.paint_arm(parts[f"{limb}_arm"], spec.cloth, spec.gloves or skin)


def paint_hat_shell(hat, color, hd, depth):
    """Start a clean crown and keep the original transparent hat layer."""
    hat["top"].fabric(color)
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), CLEAR)
        panel.fabric(color, stop=depth)


def cap_sun(panel, hd):
    panel.bitmap(2.5, 0, (".####.", "######", "######", "######", ".####."),
                 hd.shade("24374b"))
    panel.bitmap(3, 0, (".##.", "####", "####", "####", ".##."),
                 hd.shade(SUN_BLUE, 11))
    hd.radial_mark(panel, 3.95, 1.2, 12, 0.77, 0.39, SUN_WHITE)
    panel.rect((3.5, 1, 4.5, 1.5), hd.shade(SUN_WHITE))


def paint_m35_decal(panel, color, hd):
    """Fit a high-contrast shield and white sun above the M35's rim."""
    tone = panel.tone
    panel.rect((0, 0, 8, 8), CLEAR)
    panel.fill(color, stop=4)
    panel.rect((0, 3, 2, 4), CLEAR)
    panel.line(((0.5, 1.25), (2, 0.5), (5.5, 0.5), (7.5, 1.25)),
               hd.shade(color, tone + 16), 0.5)
    panel.rect((2, 3.5, 8, 4), hd.shade(color, tone - 19))
    panel.polygon(((1.5, 0), (5.45, 0), (5.45, 2.1), (3.5, 3.5), (1.5, 2.1)),
                  hd.shade("263645"))
    panel.polygon(((2, 0.35), (5, 0.35), (5, 1.95), (3.5, 3.04), (2, 1.95)),
                  hd.shade(SUN_BLUE, 5))
    hd.radial_mark(panel, 3.45, 1.45, 12, 1.28, 0.64, SUN_WHITE)
    panel.bitmap(3, 1, ("##", "##"), hd.shade(SUN_WHITE))
    panel.rect((6, 1.5, 6.5, 2), hd.shade(color, tone - 22))


def paint_service_cap(hat, color, band, hd, *, general=False):
    paint_hat_shell(hat, color, hd, 2.5)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.rect((0, 1, 8, 2.5), hd.shade(band, tone))
        panel.rect((0, 2, 8, 2.5), hd.shade(band, tone - 15))
        panel.line(((0, 0.75), (8, 0.75)), hd.shade(color, tone + 15), 0.32)
        if side in ("right", "left"):
            x = 0.5 if side == "left" else 7
            panel.rect((x, 1.5, x + 0.5, 2), hd.shade("ab935d", tone))
    front = hat["front"]
    front.rect((0, 2.5, 8, 3.5), hd.shade("302d27"))
    front.rect((0.5, 2.5, 7.5, 3), hd.shade("65513a" if general else "51483a"))
    if general:
        front.line(((0.65, 2.62), (2, 2.85), (6, 2.85), (7.35, 2.62)),
                   hd.shade("d3ae68"), 0.35)
        front.line(((1, 1.8), (7, 1.8)), hd.shade("c3a06a"), 0.32)
    cap_sun(front, hd)


def paint_rank(front, spec, hd):
    """Keep the 1936 markings distinct within each mirrored collar tab."""
    ground, metal, count, _, tape, points = hd.rank_style("guo", "", spec)
    rank = spec.collar_1936
    general = rank == "lieutenant_general"
    colonel = rank == "colonel"
    for left in (1, 4.5):
        right = left + 2.5
        front.rect((left, 0, right, 2), hd.shade(ground, -22))
        front.rect((left, 0.5, right, 1.5), hd.shade(ground))
        if general or colonel:
            front.rect((left, 0, right, 0.5), hd.shade(tape, -5))
            front.rect((left, 1.5, right, 2), hd.shade(tape, -17))
        if colonel or rank == "sergeant":
            front.rect((left, 0.75, right, 1.25), hd.shade(tape, -32))
        if rank == "captain":
            for y in (0, 1.5):
                front.rect((left, y, right, y + 0.5), hd.shade(tape, -38))
        if count == 3:
            front.bitmap(left, 1, ("#.#.#",), hd.shade(metal, 12))
        else:
            for x in (left + 0.56, right - 0.6):
                hd.radial_mark(front, x, 0.95, points, 0.51, 0.25, metal)
                front.dot(x, 0.95, 0.22, hd.shade(metal, 12))


def shoulder_tabs(parts, hd, braid):
    for limb, x in (("right", 2.25), ("left", 0.5)):
        arm = parts[f"{limb}_arm"]
        top = arm["top"]
        top.polygon(((x, 0.5), (x + 1.25, 0.5), (x + 1.25, 3),
                     (x + 0.65, 3.55), (x, 3)), hd.shade(braid, -17))
        top.rect((x + 0.25, 0.5, x + 1, 2.9), hd.shade(braid, 10))
        hd.button(top, x + 0.62, 2.9, "b59b68")
        front = arm["front"]
        front.rect((x, 0, x + 1.25, 0.5), hd.shade(braid, 5))
        arm["back"].rect((x, 0, x + 1.25, 0.5), hd.shade(braid, -13))


def tall_boot_details(parts, spec, hd):
    for limb in ("right", "left"):
        leg = parts[f"{limb}_leg"]
        for side in SIDES:
            panel = leg[side]
            tone = panel.tone
            panel.rect((0, 4, 4, 4.5), hd.shade(spec.shoes, tone + 19))
            panel.rect((0, 4.5, 4, 5), hd.shade(spec.shoes, tone - 9))
            panel.line(((0.75, 5.25), (0.85, 7.75), (0.65, 9.3)),
                       hd.shade(spec.shoes, tone + 13), 0.33)
            panel.line(((0, 9.75), (1.3, 9.5), (2.7, 9.5), (4, 9.75)),
                       hd.shade(spec.shoes, tone - 15), 0.33)


def squad_leader(parts, spec, hd):
    portrait(parts, spec, hd, skin="b78962", hair="302924", brow="stern")
    paint_m35_decal(parts["hat"]["left"], spec.cap, hd)
    front = parts["body"]["front"]
    # The shared Central Army kit has already painted the pack and grenade.
    hd.ammo_pouch(front, 0.25, 7.5, 2.6, 3, "735437")
    hd.binoculars(front, y=3.85)
    paint_rank(front, spec, hd)


def captain(parts, spec, hd):
    portrait(parts, spec, hd, skin="c49976", hair="3a2d23")
    paint_service_cap(parts["hat"], spec.cap, "55513c", hd)
    shoulder_tabs(parts, hd, "8c7952")
    body = parts["body"]
    hd.map_case(body)
    hd.paint_stock_holster(body, parts["right_leg"])
    paint_rank(body["front"], spec, hd)


def colonel(parts, spec, hd):
    portrait(parts, spec, hd, skin="b78c70", hair="3c3831", brow="stern")
    paint_service_cap(parts["hat"], spec.cap, "574235", hd)
    shoulder_tabs(parts, hd, "9a7f52")
    tall_boot_details(parts, spec, hd)
    body = parts["body"]
    hd.binoculars(body["front"], y=4.1)
    hd.paint_stock_holster(body, parts["right_leg"])
    paint_rank(body["front"], spec, hd)


def paint_cape(parts, hd):
    color = "454e41"
    jacket = parts["jacket"]
    for panel in jacket.values():
        panel.rect((0, 0, panel.width, panel.height), CLEAR)
    for side in ("right", "left", "back", "top"):
        jacket[side].fabric(color)
    front = jacket["front"]
    for x, direction in ((0, 1), (8, -1)):
        front.polygon(((x, 0.5), (x + 0.45 * direction, 0.5),
                       (x + 0.63 * direction, 4.5), (x + 1.4 * direction, 12), (x, 12)),
                      hd.shade(color, front.tone))
        front.line(((x + 0.25 * direction, 2), (x + 0.85 * direction, 11.75)),
                   hd.shade(color, front.tone + 20), 0.35)
        hd.button(front, x + 0.56 * direction, 3.25, "be9e65", 0.26)
    back = jacket["back"]
    back.polygon(((1.25, 1), (2.5, 1.5), (2, 12), (0.5, 12)),
                 hd.shade(color, back.tone + 13))
    back.polygon(((4, 1.1), (4.5, 1.65), (5.1, 12), (3.5, 12)),
                 hd.shade(color, back.tone - 12))
    back.line(((0.3, 0.6), (2, 1.45), (6, 1.45), (7.7, 0.6)),
              hd.shade(color, back.tone + 18), 0.34)
    for limb, outer_edge, fold in (("right", 0, 0.85), ("left", 4, 3.0)):
        arm = parts[f"{limb}_arm"]
        arm["top"].fabric(color)
        for side in SIDES:
            panel = arm[side]
            depth = 1.5 if side == "front" else 3
            panel.fabric(color, stop=depth)
            panel.rect((0, depth - 0.5, 4, depth), hd.shade(color, panel.tone - 13))
        skirt = parts[f"{limb}_trouser"]
        for panel in skirt.values():
            panel.rect((0, 0, 4, panel.height), CLEAR)
        for side in ("back", limb):
            panel = skirt[side]
            panel.fill(color, stop=4)
            panel.line(((fold, 0), (fold, 3.23)), hd.shade(color, panel.tone + 9), 0.4)
            panel.rect((0, 3.25, 4, 4), hd.shade(color, panel.tone - 12))
        hem = skirt["front"]
        hem.polygon(((outer_edge, 0), (1 if limb == "right" else 3, 0),
                     (outer_edge, 4)), hd.shade(color, hem.tone))


def general(parts, spec, hd):
    portrait(parts, spec, hd, skin="bc9977", hair="51463b", brow="stern")
    body = parts["body"]
    hd.paint_tunic(body, spec, "guo")
    hd.paint_belt(body, spec.belt)
    for limb in ("right", "left"):
        hd.paint_legs(parts[f"{limb}_leg"], spec)
    paint_service_cap(parts["hat"], spec.cap, "8a7048", hd, general=True)
    tall_boot_details(parts, spec, hd)
    paint_cape(parts, hd)
    shoulder_tabs(parts, hd, "bc9a60")
    paint_rank(body["front"], spec, hd)


def paint_straw_hat(hat, color, hd):
    paint_hat_shell(hat, color, hd, 3.5)
    top = hat["top"]
    for inset, light in ((0.45, -13), (1.55, -7), (2.72, 13)):
        top.draw.ellipse((*top.xy(inset, inset), *top.xy(8 - inset, 8 - inset)),
                         outline=hd.shade(color, top.tone + light), width=2)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.rect((0, 0, 8, 3.75), CLEAR)
        panel.polygon(((2, 0), (6, 0), (6.65, 1.2), (8, 2.6),
                       (8, 3.5), (0, 3.5), (0, 2.6), (1.35, 1.2)), hd.shade(color, tone))
        panel.rect((2, 0, 6, 0.5), hd.shade(color, tone + 18))
        panel.line(((1.15, 1.65), (6.85, 1.65)), hd.shade(color, tone - 11), 0.36)
        panel.rect((0, 2.5, 8, 3), hd.shade(color, tone + 19))
        panel.rect((0, 3, 8, 3.5), hd.shade(color, tone - 27))
        for x, y in ((1.15, 2.6), (2.3, 2.18), (4, 2.61), (5.3, 2.18), (6.7, 2.6)):
            panel.line(((x, y), (x + 0.55, y)), hd.shade(color, tone - 6))


def paint_sandals(leg, spec, skin, hd):
    hd.paint_legs(leg, spec)
    for side in SIDES:
        panel = leg[side]
        tone = panel.tone
        panel.fill(skin, start=8, stop=11.5)
        panel.rect((0, 7.5, 4, 8), hd.shade(spec.trousers, tone - 15))
        panel.rect((0, 11, 4, 11.5), hd.shade(spec.shoes, tone + 17))
        panel.rect((0, 11.5, 4, 12), hd.shade(spec.shoes, tone - 22))
        panel.rect((0, 8.5, 4, 9), hd.shade(spec.shoes, tone - 16))
        points = ((0.1, 9), (2, 10.6), (3.9, 9)) if side == "front" else ((0, 9.05), (4, 9.05))
        panel.line(points, hd.shade(spec.shoes, tone - 22), 0.82)
        panel.line(points, hd.shade(spec.shoes, tone + 32), 0.43)
        for x in (0.5, 1.5, 2.5, 3.5):
            panel.line(((x, 11.1), (x, 11.55)), hd.shade(spec.shoes, tone - 11))


def repair_patch(panel, x, y, color, hd):
    tone = panel.tone
    panel.rect((x, y, x + 2, y + 2.5), hd.shade(color, tone - 17))
    panel.rect((x + 0.25, y + 0.25, x + 1.75, y + 2.25), hd.shade(color, tone))
    panel.line(((x + 0.45, y + 0.25), (x + 1.45, y + 0.25)), hd.shade(color, tone + 18))
    panel.line(((x + 1.58, y + 1.15), (x + 1.58, y + 2)), hd.shade(color, tone + 18))


def sichuan(parts, spec, hd):
    skin = spec.skin
    portrait(parts, spec, hd, skin=skin, hair="3c2e24", brow="stern")
    paint_straw_hat(parts["hat"], spec.cap, hd)
    body = parts["body"]
    hd.paint_tunic(body, spec, "guo")
    hd.paint_belt(body, spec.belt)
    for limb in ("right", "left"):
        paint_sandals(parts[f"{limb}_leg"], spec, skin, hd)
    repair_patch(body["back"], 5.2, 4.5, "766e59", hd)
    repair_patch(parts["left_arm"]["front"], 1, 4.5, "9a886c", hd)
    repair_patch(parts["right_leg"]["front"], 0.75, 2.75, "897b60", hd)
    hd.shoulder_strap(body, 0.65, 6.7, 8.35, "6d533d", 0.96)
    front = body["front"]
    for x, y in ((1.45, 1.55), (2.5, 3), (3.55, 4.45), (4.6, 5.9), (5.65, 7.35)):
        front.rect((x - 0.5, y - 0.5, x + 0.5, y + 0.75), hd.shade("523f30"))
        front.rect((x - 0.25, y - 0.77, x + 0.25, y + 0.32), hd.shade("b99861"))
        front.rect((x - 0.5, y + 0.25, x + 0.5, y + 0.67), hd.shade("84684c"))


def dadao(parts, spec, hd):
    portrait(parts, spec, hd, skin="bd9068", hair="2f2d27", brow="stern")
    hat = parts["hat"]
    paint_hat_shell(hat, spec.cap, hd, 2.5)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.rect((0, 1.5, 8, 2), hd.shade(spec.cap, tone + 21))
        panel.rect((0, 2, 8, 2.5), hd.shade(spec.cap, tone - 22))
    body = parts["body"]
    hd.shoulder_strap(body, 2.15, 6.9, 8.7, "827055", 0.66)
    hd.ammo_pouch(body["front"], 0.3, 7.55, 2.45, 2.9, "655140")
    back = body["back"]
    back.polygon(((4.65, 3.7), (6.2, 4.65), (5.48, 6.45), (4.15, 8.48),
                  (2.65, 10.05), (0.68, 11.32), (0.18, 10.55), (0.65, 8.75),
                  (1.62, 7.3)), hd.shade("3b4646"))
    back.polygon(((4.77, 4.08), (5.85, 4.77), (5.15, 6.33), (3.93, 8.28),
                  (2.4, 9.85), (0.72, 10.92), (0.52, 10.36), (1.02, 8.88),
                  (1.9, 7.52)), hd.shade("87918e"))
    back.line(((5.73, 4.9), (4.95, 6.6), (3.65, 8.5), (2.2, 9.88), (0.68, 10.85)),
              hd.shade("c8ccc0"), 0.52)
    back.line(((6.17, 0.55), (5.25, 3.92)), hd.shade("4a3730"), 1.13)
    back.line(((6.03, 0.7), (5.16, 3.75)), hd.shade("89644b"), 0.38)
    back.line(((4.12, 3.48), (6.34, 4.47)), hd.shade("b29a69"), 0.57)
    hd.button(back, 6.2, 0.53, "ae9463", 0.35)
    back.polygon(((5.84, 1.4), (6.44, 1.15), (7.24, 1.9), (7.82, 3.47),
                  (7.12, 3.04), (7.33, 4.85), (6.5, 4.14), (6.4, 2.62)),
                 hd.shade("a53934"))
    back.polygon(((5.88, 1.34), (6.42, 1.35), (6.93, 2.07), (7.16, 3.1),
                  (6.66, 2.66), (6.08, 1.92)), hd.shade("e06450"))


def paint_fur_cap(hat, color, hd):
    paint_hat_shell(hat, color, hd, 2.5)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        left, bottom, right = {
            "front": (0.65, 3, 7.35), "left": (1.55, 5.5, 8),
            "right": (0, 5.5, 6.45), "back": (0, 4.5, 8),
        }[side]
        panel.polygon(((left, 1), (right, 1), (right, bottom - 0.65),
                       (right - 0.65, bottom), (left + 0.65, bottom), (left, bottom - 0.65)),
                      hd.shade(color, tone + 17))
        panel.rect((left + 0.5, 1.45, right - 0.5, 1.95), hd.shade(color, tone + 29))
        panel.line(((left + 0.65, bottom - 0.34), (right - 0.65, bottom - 0.34)),
                   hd.shade(color, tone - 15), 0.43)
        for x in (left + 0.9, (left + right) / 2, right - 1.2):
            panel.line(((x, 2.1), (x + 0.34, 2.55)), hd.shade(color, tone + 4))


def northeast(parts, spec, hd):
    portrait(parts, spec, hd, skin="b8876c", hair="342a26")
    paint_fur_cap(parts["hat"], spec.cap, hd)
    body = parts["body"]
    hd.shoulder_strap(body, 6.9, 1.4, 8.45, "6c5947")
    hd.ammo_pouch(body["front"], 5.05, 7.65, 2.65, 3.35, "705444")
    back = body["back"]
    hd.ammo_pouch(back, 2.4, 5.9, 3.55, 4.25, "77735c", "ab986b")
    back.polygon(((0.35, 3.2), (0.85, 2.55), (6.9, 2.55), (7.65, 3.08),
                  (7.65, 4.9), (6.9, 5.4), (0.85, 5.4), (0.35, 4.85)),
                 hd.shade("44493f"))
    back.rect((0.85, 3, 7.1, 4.9), hd.shade("7a7b66"))
    back.rect((1.1, 3.1, 6.9, 3.6), hd.shade("999983"))
    for x in (1.65, 6.25):
        hd.strap(back, ((x, 2.5), (x, 5.45)), "725942", 0.52)


def paint_m1(hat, color, hd):
    paint_hat_shell(hat, color, hd, 3.5)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.line(((0.45, 1.1), (2.1, 0.6), (5.65, 0.6), (7.55, 1.12)),
                   hd.shade(color, tone + 19), 0.43)
        panel.rect((0, 2.5, 8, 3), hd.shade(color, tone + 7))
        panel.rect((0, 3, 8, 3.5), hd.shade(color, tone - 17))
        if side in ("right", "left"):
            x = 1 if side == "left" else 6.5
            panel.rect((x, 3.5, x + 1, 4.25), hd.shade("786846", tone))
    front = hat["front"]
    front.rect((0.5, 3, 7.5, 3.5), hd.shade(color, -11))


def paint_canvas_gaiters(leg, spec, hd):
    for side in SIDES:
        panel = leg[side]
        color, tone = spec.puttees, panel.tone
        panel.fill(color, start=6.5, stop=10.5)
        panel.rect((0, 6.5, 4, 7), hd.shade(color, tone - 18))
        panel.rect((0, 10, 4, 10.5), hd.shade(color, tone - 20))
        panel.line(((0.8, 7), (1.15, 9.85)), hd.shade(color, tone + 16), 0.35)
        if side in ("right", "left"):
            for y in (7.3, 8.3, 9.3):
                panel.rect((2.5, y, 3.4, y + 0.38), hd.shade(color, tone - 24))


def expedition(parts, spec, hd):
    portrait(parts, spec, hd, skin="bf916b", hair="342c20")
    paint_m1(parts["hat"], spec.cap, hd)
    for limb in ("right", "left"):
        leg = parts[f"{limb}_leg"]
        hd.paint_legs(leg, replace(spec, puttees=None))
        paint_canvas_gaiters(leg, spec, hd)
    body = parts["body"]
    webbing = "bfae85"
    for side in SIDES:
        panel = body[side]
        panel.fill(webbing, 7.5, 8.75)
        panel.line(((0, 8.55), (panel.width, 8.55)), hd.shade(webbing, panel.tone - 22))
    front, back = body["front"], body["back"]
    hd.buckle(front, 7.25, "897e5e")
    for x, offset in ((1.05, 0.45), (6.95, -0.45)):
        hd.strap(front, ((x, 0), (x, 2.2), (x + offset, 7.5)), webbing, 0.7)
        hd.strap(body["top"], ((x, 0), (x, 4)), webbing, 0.7)
        hd.strap(back, ((x, 0), (x - offset, 2.35)), webbing, 0.7)
    for x in (0.38, 5.05):
        hd.ammo_pouch(front, x, 6.75, 2.5, 3.35, "777b54", "c7b992")
    hd.ammo_pouch(back, 0.95, 1.75, 6.1, 6.35, "747b53", "b3a47b")
    back.rect((1.6, 2.05, 6.4, 2.48), hd.shade("9b9e74"))
    for x in (2.3, 5.6):
        hd.strap(back, ((x, 3.1), (x, 7.45)), "a09469", 0.55)
        hd.button(back, x, 5.75, "c3b58a")
    back.polygon(((5.2, 8), (6.7, 8), (7.35, 8.75), (7.35, 10.35),
                  (6.8, 10.9), (5.15, 10.9), (4.68, 10.23), (4.68, 8.7)),
                 hd.shade("5e624c"))
    back.rect((5.4, 7.48, 6.55, 8.5), hd.shade("4d5341"))
    back.line(((5.18, 8.95), (5.1, 10.25), (6.6, 10.25)), hd.shade("959573"), 0.4)


def paint_mp_armband(sleeve, hd):
    cloth = "dfdac2"
    for side in SIDES:
        panel = sleeve[side]
        panel.rect((0, 0, 4, 12), CLEAR)
        panel.fill(cloth, 2.5, 7.5)
        panel.rect((0, 2.5, 4, 3), hd.shade(cloth, panel.tone + 10))
        panel.rect((0, 7, 4, 7.5), hd.shade(cloth, panel.tone - 23))
    outer = sleeve["left"]
    outer.fill(cloth, 0.5, 10)
    outer.rect((0, 0.5, 4, 1), hd.shade(cloth, outer.tone + 10))
    outer.rect((0, 9.5, 4, 10), hd.shade(cloth, outer.tone - 23))
    outer.bitmap(0, 1, MP_INSCRIPTION, hd.shade("35372f"))


def military_police(parts, spec, hd):
    portrait(parts, spec, hd, skin="bd9476", hair="342d28", brow="stern")
    paint_service_cap(parts["hat"], spec.cap, "3b493e", hd)
    shoulder_tabs(parts, hd, "798167")
    tall_boot_details(parts, spec, hd)
    paint_mp_armband(parts["left_sleeve"], hd)
    front = parts["body"]["front"]
    hd.buckle(front, 7.25, "b5a988")
    hd.ammo_pouch(front, 5.22, 7.75, 2.48, 2.94, "4d4437", "8e846a")


def paint_fedora(hat, color, hd):
    paint_hat_shell(hat, color, hd, 3)
    top = hat["top"]
    top.polygon(((2.8, 0.6), (4.65, 0.8), (5.1, 7), (3.15, 7.2)),
                hd.shade(color, -12))
    top.line(((2.8, 1), (3.1, 6.75)), hd.shade(color, 19), 0.42)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.polygon(((0, 0), (0.65, 0), (0, 0.72)), CLEAR)
        panel.polygon(((7.35, 0), (8, 0), (8, 0.72)), CLEAR)
        panel.rect((0, 1.5, 8, 2.5), hd.shade("37302c", tone))
        if side == "front":
            panel.polygon(((0, 3.0), (1.5, 2.45), (6.5, 2.45), (8, 3.0),
                           (8, 3.5), (6, 2.94), (2, 2.94), (0, 3.5)), hd.shade(color, tone + 20))
        else:
            panel.rect((0, 2.5, 8, 3), hd.shade(color, tone + 17))


def paint_trench(parts, spec, hd):
    color = spec.cloth
    jacket = parts["jacket"]
    for side, panel in jacket.items():
        panel.fabric(color)
        if side in SIDES:
            panel.rect((0, 7.6, panel.width, 8.65), hd.shade(color, panel.tone - 31))
            panel.line(((0, 7.65), (panel.width, 7.65)), hd.shade(color, panel.tone - 11), 0.35)
    front = jacket["front"]
    front.polygon(((2.15, 0), (5.6, 0), (5.15, 2.3), (4, 5.25), (2.75, 2.1)),
                  hd.shade("e0d1b7"))
    front.polygon(((3.65, 0.6), (4.37, 0.6), (4.22, 1.35), (4.42, 3.65),
                   (4, 4.8), (3.55, 3.75), (3.82, 1.35)), hd.shade("52423b"))
    front.polygon(((0.8, 0), (2.3, 0), (3.12, 2.48), (4, 5.24),
                   (1.85, 3.28), (2.06, 2.18), (1.15, 1.8)), hd.shade(color, 22))
    front.polygon(((5.5, 0), (7.15, 0), (6.7, 1.85), (5.82, 2.21),
                   (6.07, 3.29), (4, 5.55), (5.05, 2.26)), hd.shade(color, -20))
    front.line(((4, 5.3), (4.3, 7.5)), hd.shade(color, -24), 0.4)
    front.line(((4.35, 8.65), (4.35, 12)), hd.shade(color, -24), 0.42)
    for x in (2.13, 5.83):
        for y in (5.05, 6.52, 9.56, 10.85):
            hd.button(front, x, y, "695340", 0.24)
    for x, step in ((0.45, 0.92), (7.55, -0.92)):
        front.line(((x, 9.1), (x + step, 10.65)), hd.shade(color, -20), 0.5)
    front.rect((3.25, 7.5, 4.75, 8.75), hd.shade("b49a6e"))
    front.rect((3.65, 7.84, 4.43, 8.37), hd.shade(color, -30))
    back = jacket["back"]
    back.polygon(((0, 0), (8, 0), (8, 2.1), (6.2, 3.2), (1.4, 3.2), (0, 2.3)),
                 hd.shade(color, back.tone + 9))
    back.line(((0, 2.27), (1.45, 3.25), (6.2, 3.25), (8, 2.1)),
              hd.shade(color, back.tone - 24), 0.38)
    back.line(((4, 3.4), (4, 7.53)), hd.shade(color, back.tone - 19))
    back.line(((4, 8.65), (4, 11.75)), hd.shade(color, back.tone - 19))
    for limb in ("right", "left"):
        skirt = parts[f"{limb}_trouser"]
        for side in SIDES:
            panel = skirt[side]
            panel.rect((0, 0, 4, 12), CLEAR)
            panel.fill(color, stop=5.5)
            panel.rect((0, 5, 4, 5.5), hd.shade(color, panel.tone - 19))
        x = 3.78 if limb == "left" else 0.22
        skirt["back"].line(((x, 0), (x, 5)), hd.shade(color, -33), 0.45)


def juntong(parts, spec, hd):
    portrait(parts, spec, hd, skin=spec.skin, hair="382e27")
    paint_fedora(parts["hat"], spec.cap, hd)
    face = parts["head"]["front"]
    face.rect((0.5, 3.5, 3.5, 5), hd.shade("2e3433"))
    face.rect((4.5, 3.5, 7.5, 5), hd.shade("2e3433"))
    face.rect((3.5, 3.5, 4.5, 4), hd.shade("3d352e"))
    for x in (1, 5):
        face.rect((x, 3.5, x + 1.5, 4), hd.shade("67716b"))
    for limb in ("right", "left"):
        hd.paint_legs(parts[f"{limb}_leg"], spec)
    paint_trench(parts, spec, hd)


HD = {
    "central_squad_leader": squad_leader,
    "central_captain": captain,
    "central_colonel": colonel,
    "central_general": general,
    "sichuan_soldier": sichuan,
    "dadao_soldier": dadao,
    "northeast_army": northeast,
    "expedition_soldier": expedition,
    "military_police": military_police,
    "juntong_agent": juntong,
}
