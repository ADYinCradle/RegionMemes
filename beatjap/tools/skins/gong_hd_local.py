"""HD details for Gong's irregular and support units, in classic UV units."""


SIDES = ("right", "front", "left", "back")
MEDIC_CROSS = (
    "...##...",
    "...##...",
    ".######.",
    ".######.",
    ".######.",
    "...##...",
    "...##...",
)


def paint_civilian(parts, spec, hd):
    """Paint a cloth jacket with a soft collar and cloth-loop closures."""
    body = parts["body"]
    cloth = spec.cloth
    for panel in body.values():
        panel.fabric(cloth)
    for side in SIDES:
        panel = body[side]
        panel.rect((0, 11, panel.width, 11.5), hd.shade(cloth, panel.tone + 6))
        panel.rect((0, 11.5, panel.width, 12), hd.shade(cloth, panel.tone - 13))

    front = body["front"]
    front.polygon(((1.5, 0), (6.5, 0), (4.5, 2), (3.5, 2)), hd.shade(cloth, -21))
    front.polygon(((1.25, 0), (2.5, 0), (4, 1.75), (3.25, 2.75)), hd.shade(cloth, 13))
    front.polygon(((5.5, 0), (6.75, 0), (4.75, 2.5), (4, 1.75)), hd.shade(cloth, 8))
    front.rect((3.5, 2, 4, 11), hd.shade(cloth, -15))
    front.rect((4, 2.5, 4.5, 11), hd.shade(cloth, 8))
    for y in (3.5, 5.5, 7.5, 9.5):
        front.rect((2.75, y, 5.25, y + 0.5), hd.shade(cloth, -12))
        front.rect((3.5, y, 4.5, y + 0.5), hd.shade(cloth, 20))

    back = body["back"]
    back.line(((0.5, 1.25), (2, 1.75), (6, 1.75), (7.5, 1.25)), hd.shade(cloth, -17))
    for x, end in ((1, 6.5), (6.75, 7.5)):
        back.line(((x, 3.5), (x, end - 1), (x + 0.5, end)), hd.shade(cloth, -12))
    for limb in ("right", "left"):
        hd.paint_arm(parts[f"{limb}_arm"], cloth, spec.skin)
        hd.paint_legs(parts[f"{limb}_leg"], spec)


def paint_towel(hat, cloth, hd):
    hat["top"].fabric(cloth)
    hat["top"].line(((1, 0), (3, 3.5), (6.5, 8)), hd.shade(cloth, 3), 0.5)
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), (0, 0, 0, 0))
        panel.fabric(cloth, stop=2.5)
        panel.rect((0, 2, 8, 2.5), hd.shade(cloth, panel.tone - 23))
    front = hat["front"]
    front.polygon(((0, 1.5), (2, 0.75), (6.5, 0), (8, 0), (8, 0.5),
                   (4, 1.25), (0, 2)), hd.shade(cloth, 14))
    back = hat["back"]
    back.polygon(((5, 2), (5.5, 2.75), (3.75, 5.5), (2.5, 5), (4.25, 2)),
                 hd.shade(cloth, -32))
    back.polygon(((5.25, 2), (6, 2.5), (6.75, 6.25), (5.5, 6.5), (4.75, 3)),
                 hd.shade(cloth, -15))
    back.line(((5.25, 2.5), (6, 6)), hd.shade(cloth, 7), 0.5)
    back.polygon(((4, 1.75), (4.75, 1.25), (5.75, 1.5), (6, 2.25),
                  (5.25, 3), (4.25, 2.75)), hd.shade(cloth, 7))


def paint_bandolier(body, hd):
    leather = "92704b"
    hd.shoulder_strap(body, 1.2, 6.75, 9.2, leather, 1.25)
    front = body["front"]
    for x, y in ((2.35, 2), (3.4, 3.75), (4.45, 5.5), (5.5, 7.25)):
        front.line(((x - 0.95, y + 0.45), (x + 0.95, y - 0.6)), hd.shade("5b4531"), 1.05)
        front.line(((x - 0.8, y + 0.25), (x + 0.9, y - 0.6)), hd.shade("d6b57d"), 0.65)
        front.line(((x - 0.2, y - 0.34), (x + 0.14, y + 0.28)), hd.shade(leather, -19), 0.5)
    hd.ammo_pouch(front, 5.15, 8.55, 2.65, 3.15, "78573c")


def guerrilla(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "332b25", "stern")
    paint_towel(parts["hat"], spec.cap, hd)
    paint_civilian(parts, spec, hd)
    paint_bandolier(parts["body"], hd)


def paint_stock(panel, center, y, height, tilt, hd):
    """Paint a tapered wood case with a dark retaining band."""
    tone = panel.tone
    end = center + tilt
    panel.polygon(((center - 1, y), (center + 1, y), (center + 0.85, y + 1.75),
                   (end + 0.55, y + height - 0.65), (end + 0.15, y + height),
                   (end - 0.45, y + height - 0.2), (center - 0.8, y + 1.75)),
                  hd.shade("51382b", tone))
    panel.polygon(((center - 0.65, y + 0.25), (center + 0.65, y + 0.25),
                   (center + 0.57, y + 1.75), (end + 0.27, y + height - 0.61),
                   (end - 0.25, y + height - 0.32), (center - 0.55, y + 1.75)),
                  hd.shade("9e6946", tone))
    panel.line(((center - 0.45, y + 0.55), (center - 0.35, y + 1.7),
                (end - 0.1, y + height - 0.7)), hd.shade("c08b5b", tone), 0.35)
    panel.rect((center - 0.85, y + 1, center + 0.88, y + 1.5), hd.shade("48372c", tone))


def paint_twin_holsters(parts, hd):
    body = parts["body"]
    top, height = 9.25, 7.25
    for limb, edge, lean in (("right", 0.95, 0.4), ("left", 3.05, -0.4)):
        leg = parts[f"{limb}_leg"]
        offset = 0 if limb == "right" else 4
        # The same silhouette crosses the waist-to-thigh UV seam.
        for side, body_x, leg_x, tilt in (("front", offset + edge, edge, lean),
                                         (limb, 2, 2, 0.35),
                                         ("back", 8 - offset - edge, 4 - edge, -lean)):
            panel = body[side]
            hd.strap(panel, ((body_x, 7.75), (body_x, top + 0.5)), "7b553c", 0.8)
            panel.rect((body_x - 0.5, 8.5, body_x + 0.5, 9), hd.shade("ad8c60", panel.tone))
            paint_stock(panel, body_x, top, height, tilt, hd)
            paint_stock(leg[side], leg_x, top - panel.height, height, tilt, hd)


def armed_work_team(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, spec.hair, "stern")
    paint_civilian(parts, spec, hd)
    hd.paint_belt(parts["body"], spec.belt)
    paint_twin_holsters(parts, hd)


def paint_rifle_sling(body, hd):
    hd.shoulder_strap(body, 1.2, 6.2, 9.1, "766044", 0.72)
    back = body["back"]
    back.line(((6.8, 0), (3.45, 6.05)), hd.shade("363a38"), 0.85)
    back.line(((6.85, 0), (4.6, 4.1)), hd.shade("6f7470"), 0.3)
    back.polygon(((4.4, 2.65), (5.15, 3.05), (3.45, 6.35), (2.6, 6.45)), hd.shade("624733"))
    back.line(((4.55, 3), (2.95, 6)), hd.shade("a37950"), 0.4)
    back.line(((3.65, 4.85), (2.5, 6.9)), hd.shade("41433e"), 0.95)
    back.line(((3.4, 5.1), (2.7, 6.35)), hd.shade("777b74"), 0.35)
    back.polygon(((2.45, 6.1), (3.25, 6.4), (3, 7.5), (2.65, 8), (2.45, 10.7),
                  (1.85, 11.15), (0.2, 10.45), (1, 8.45)), hd.shade("523a2b"))
    back.polygon(((2.6, 6.65), (2.8, 7.3), (2.2, 8.3), (2.05, 10.65),
                  (0.75, 10.15), (1.35, 8.5)), hd.shade("94623e"))
    back.line(((2.45, 7.1), (1.5, 8.8), (1.08, 10.05)), hd.shade("b58858"), 0.45)


def militia(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "423326")
    paint_civilian(parts, spec, hd)
    body = parts["body"]
    hd.pocket(body["front"], 5.15, 3.1, 2.0, 2.25, spec.cloth, "675846")
    paint_rifle_sling(body, hd)


def paint_scarf(body, hd):
    front = body["front"]
    front.polygon(((1.25, 0), (2.75, 0), (4, 1.15), (5.25, 0), (6.75, 0),
                   (5, 2.05), (4, 2.7), (2.85, 2.05)), hd.shade("b74843"))
    front.polygon(((3.45, 2), (4.45, 2.5), (3.65, 5.25), (2.55, 4.65)), hd.shade("9f3b39"))
    front.polygon(((4, 2), (4.7, 1.95), (5.85, 4.1), (4.65, 4.6), (4.2, 3.55)), hd.shade("c35047"))
    front.polygon(((3.25, 1.75), (4.25, 1.45), (4.9, 2.15), (4.4, 2.85),
                   (3.5, 2.6)), hd.shade("d26656"))
    front.line(((1.75, 0), (3.25, 1.25)), hd.shade("d26656"), 0.4)
    back = body["back"]
    back.polygon(((1.25, 0), (6.75, 0), (5.55, 1.95), (4, 3.25), (2.45, 1.95)),
                 hd.shade("a6403c"))
    back.line(((1.75, 0.1), (2.75, 1.55), (4, 2.75)), hd.shade("c65549"), 0.45)


def children_corps(parts, spec, hd):
    head = parts["head"]
    hd.paint_head(head, spec.skin, spec.hair)
    front = head["front"]
    front.rect((1, 3, 3, 3.5), hd.shade(spec.skin, front.tone))
    front.rect((5, 3, 7, 3.5), hd.shade(spec.skin, front.tone))
    for x in (1.5, 5.5):
        front.rect((x, 2.75, x + 1.5, 3.25), hd.shade(spec.hair, 15))
    paint_civilian(parts, spec, hd)
    paint_scarf(parts["body"], hd)
    for limb in ("right", "left"):
        for side in SIDES:
            panel = parts[f"{limb}_leg"][side]
            panel.fill(spec.skin, start=7, stop=10)
            panel.rect((0, 6, 4, 6.5), hd.shade(spec.trousers, panel.tone + 9))
            panel.rect((0, 6.5, 4, 7), hd.shade(spec.trousers, panel.tone - 16))


def paint_winter_cap(hat, wool, hd):
    # The turned-up front leaves the sample's eyebrow line unobstructed.
    fur = "a08a6d"
    hat["top"].fabric(wool)
    for points in (((4, 0.25), (4, 7.75)), ((0.25, 4), (7.75, 4))):
        hat["top"].line(points, hd.shade(wool, -10))
    for side in SIDES:
        panel = hat[side]
        panel.rect((0, 0, 8, 8), (0, 0, 0, 0))
        panel.fabric(wool, stop=2.75)
        if side == "front":
            band = ((0, 1.25), (1, 0.75), (7, 0.75), (8, 1.25), (8, 4.5),
                    (7.25, 4.5), (7.25, 2.75), (0.75, 2.75), (0.75, 4.5), (0, 4.5))
        else:
            band = ((0, 1.25), (8, 1.25), (8, 4.5), (7.2, 5.45), (0.8, 5.45), (0, 4.5))
        panel.polygon(band, hd.shade(fur, panel.tone - 17))
        panel.line(((0.2, 1.5), (2.2, 1.15), (6, 1.15), (7.75, 1.5)),
                   hd.shade(fur, panel.tone + 7), 0.5)
        if side != "front":
            panel.line(((1, 4.7), (7, 4.7)), hd.shade(fur, panel.tone - 25), 0.5)
        if side in ("right", "left"):
            front_edge = 5.5 if side == "right" else 2.5
            panel.line(((front_edge, 1.5), (front_edge, 3.6),
                        (front_edge + (0.6 if side == "left" else -0.6), 4.3)),
                       hd.shade(fur, panel.tone - 30), 0.5)


def paint_quilted_jacket(parts, spec, hd):
    body = parts["body"]
    cloth = spec.cloth
    for panel in body.values():
        panel.fabric(cloth)
    for limb in ("right", "left"):
        hd.paint_arm(parts[f"{limb}_arm"], cloth, spec.skin)
        hd.paint_legs(parts[f"{limb}_leg"], spec)

    for part in ("body", "right_arm", "left_arm"):
        for side in SIDES:
            panel = parts[part][side]
            if part != "body":
                panel.fabric(cloth, stop=9)
            for y in ((3, 6, 9) if part == "body" else (3, 6)):
                seam = ((0, y), (panel.width * 0.55, y + 0.2), (panel.width, y))
                panel.line(seam, hd.shade(cloth, panel.tone - 14), 0.45)
                panel.line(tuple((x, sy + 0.5) for x, sy in seam), hd.shade(cloth, panel.tone + 7))
    front = body["front"]
    front.rect((3.25, 0, 4.75, 12), hd.shade(cloth, 9))
    front.rect((3.25, 0, 3.75, 12), hd.shade(cloth, -21))
    front.polygon(((0.75, 0), (2.9, 0), (3.75, 1.45), (2, 1.6)), hd.shade("ac9176"))
    front.polygon(((5.1, 0), (7.25, 0), (6, 1.6), (4.3, 1.45)), hd.shade("9b8068"))
    for y in (3.25, 5.75, 9.75):
        front.rect((2.75, y, 5.25, y + 0.5), hd.shade(cloth, -20))
        front.rect((3.75, y, 4.75, y + 0.5), hd.shade("a48a6c"))
    hd.paint_belt(body, spec.belt)


def nekou_soldier(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "3a2d24", "stern")
    paint_winter_cap(parts["hat"], spec.cap, hd)
    paint_quilted_jacket(parts, spec, hd)


def paint_satchel(body, canvas, webbing, hd):
    """Wrap a canvas bag and its flap around the left hip."""
    hd.shoulder_strap(body, 1.35, 6.55, 9, webbing, 0.8)
    for side, left, right in (("front", 4.5, 8), ("left", 0, 4), ("back", 0, 3.5)):
        panel = body[side]
        tone = panel.tone
        panel.polygon(((left, 8), (left + 0.5, 7.5), (right - 0.5, 7.5), (right, 8),
                       (right, 11.25), (right - 0.4, 11.75), (left + 0.4, 11.75), (left, 11.25)),
                      hd.shade(canvas, tone - 31))
        panel.rect((left + 0.5, 8.25, right - 0.5, 11.25), hd.shade(canvas, tone))
        panel.polygon(((left + 0.25, 7.75), (right - 0.25, 7.75), (right - 0.25, 8.75),
                       (right - 0.75, 9.25), (left + 0.75, 9.25), (left + 0.25, 8.75)),
                      hd.shade(canvas, tone + 16))
        panel.rect((left + 0.5, 7.75, right - 0.5, 8.25), hd.shade(canvas, tone + 28))


def medic(parts, spec, hd):
    sleeve = parts["left_sleeve"]
    cloth = "dfd3b8"
    hd.paint_armband(sleeve, MEDIC_CROSS, spec.armband_ink, cloth)
    for side in ("front", "back"):
        panel = sleeve[side]
        panel.bitmap(0, 3.5, MEDIC_CROSS, hd.shade(spec.armband_ink, panel.tone))

    body = parts["body"]
    paint_satchel(body, "b3a68a", "8d806a", hd)
    for side, x in (("front", 6.25), ("left", 2), ("back", 1.75)):
        panel = body[side]
        panel.rect((x - 1.25, 8.75, x + 1.25, 11.25), hd.shade(cloth, panel.tone))
        panel.rect((x - 1, 9.75, x + 1, 10.25), hd.shade(spec.armband_ink, panel.tone))
        panel.rect((x - 0.25, 9, x + 0.25, 11), hd.shade(spec.armband_ink, panel.tone))


def messenger(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "362a23", "stern")
    body = parts["body"]
    paint_satchel(body, "94825b", "887550", hd)
    for side, x in (("front", 6.25), ("left", 2), ("back", 1.75)):
        panel = body[side]
        hd.strap(panel, ((x, 8), (x, 10.75)), "655037", 0.6)
        hd.button(panel, x, 10.05, "bc9c64", 0.32, panel.tone)
    back = body["back"]
    back.polygon(((0.5, 8.75), (1, 6.45), (2.55, 6.7), (3, 7.35), (2.75, 8.85)),
                 hd.shade("cabc97"))
    back.polygon(((2.55, 6.7), (3, 7.35), (2.45, 7.25)), hd.shade("e7d9b2"))
    back.line(((1.2, 7.25), (2, 7.4)), hd.shade("8a7b65"))
    back.rect((0.45, 8, 3.05, 8.5), hd.shade("aa956e", back.tone))
    hd.strap(back, ((1.75, 8), (1.75, 9.3)), "655037", 0.6)


def paint_apron(body, hd):
    linen = "c8ba9c"
    tie = "a58d69"
    front = body["front"]
    hd.strap(front, ((2, 0), (2.75, 1.8), (4, 2.5), (5.25, 1.8), (6, 0)), tie, 0.55)
    for side in ("front", "right", "left", "back"):
        panel = body[side]
        panel.rect((0, 7.75, panel.width, 8.5), hd.shade(tie, panel.tone))
    front.polygon(((2.25, 2), (5.75, 2), (5.75, 6), (7.65, 8.15), (7.65, 11.7),
                   (0.35, 11.7), (0.35, 8.15), (2.25, 6)), hd.shade(linen))
    front.polygon(((5.25, 2.25), (5.75, 2.25), (5.75, 6), (7.65, 8.15), (7.65, 11.7),
                   (6.5, 11.7), (6.5, 8.5), (5.25, 6.25)), hd.shade(linen, -16))
    front.rect((2.25, 2, 5.75, 2.5), hd.shade(linen, 16))
    front.rect((0.4, 11.15, 7.6, 11.7), hd.shade(linen, -23))
    front.line(((0.5, 8.15), (2.75, 7.9), (5.25, 7.9), (7.5, 8.15)), hd.shade(linen, -14))
    hd.pocket(front, 2, 8.7, 4.05, 2.2, linen, tie)


def paint_cooking_pot(body, hd):
    back = body["back"]
    for x, end in ((1.2, 2.3), (6.8, 5.7)):
        hd.strap(back, ((x, 0), (end, 9.65)), "a58d69", 0.65)
    for x in (0.1, 6.65):
        back.rect((x, 4.35, x + 1.25, 6.15), hd.shade("292c2b"))
        back.rect((x + 0.3, 4.8, x + 0.95, 5.65), hd.shade("737970"))
    back.draw.ellipse((*back.xy(0.65, 1.5), *back.xy(7.35, 9.45)), fill=hd.shade("2c302f"))
    back.draw.ellipse((*back.xy(1.1, 1.8), *back.xy(6.9, 8.75)), fill=hd.shade("525952"))
    back.draw.ellipse((*back.xy(1.5, 2.4), *back.xy(6.5, 8.2)), fill=hd.shade("393d38"))
    back.line(((1.65, 3.75), (2.45, 2.6), (3.7, 2.25), (5.1, 2.4)), hd.shade("81867c"), 0.5)
    back.rect((3.25, 4.75, 4.75, 5.75), hd.shade("282c2b"))
    back.rect((3.5, 4.75, 4.5, 5.25), hd.shade("6e756b"))


def cook_squad_leader(parts, spec, hd):
    body = parts["body"]
    paint_apron(body, hd)
    paint_cooking_pot(body, hd)


HD = {
    "guerrilla": guerrilla,
    "armed_work_team": armed_work_team,
    "militia": militia,
    "children_corps": children_corps,
    "nekou_soldier": nekou_soldier,
    "medic": medic,
    "messenger": messenger,
    "cook_squad_leader": cook_squad_leader,
}
