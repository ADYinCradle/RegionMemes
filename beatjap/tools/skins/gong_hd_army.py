"""128px uniforms for the Eighth Route and New Fourth Army regulars."""

from dataclasses import replace


SIDES = ("right", "front", "left", "back")

# Read down the outside of the sleeve. Each letter stays on the same UV face.
N4A_GLYPH = (
    "..#..#..",
    "..##.#..",
    "..#.##..",
    "..#..#..",
    "........",
    "..#.#...",
    "..#.#...",
    "..###...",
    "....#...",
    "........",
    "...##...",
    "..#..#..",
    "..####..",
    "..#..#..",
)


def paint_rifle_sling(body, hd, canvas):
    hd.shoulder_strap(body, 1.15, 6.15, 7.75, canvas, 0.5)
    back = body["back"]
    # The stock follows the sling to the left of the rear seam.
    back.line(((6.45, 0.15), (3.4, 6.65)), hd.shade("383d39"), 0.68)
    back.line(((6.15, 0.15), (3.18, 6.55)), hd.shade("71776a"))
    back.polygon(((3.07, 5.9), (3.82, 6.35), (3.1, 8.45), (2.35, 11.05),
                  (0.65, 10.55), (1.6, 8.05)), hd.shade("48372c"))
    back.polygon(((3.04, 6.35), (3.38, 6.58), (2.67, 8.5), (2.1, 10.62),
                  (1.04, 10.34), (1.95, 8.02)), hd.shade("876343"))
    back.line(((2.91, 6.88), (2.15, 8.28), (1.52, 9.85)), hd.shade("ad8859"), 0.33)
    back.line(((0.83, 10.55), (2.29, 10.98)), hd.shade("333630"), 0.33)


def paint_rifleman_kit(body, hd, canvas, pouches):
    paint_rifle_sling(body, hd, canvas)
    hd.grenade(body["front"], 1.2, 7.75)
    hd.ammo_pouch(body["front"], 5.32, 7.5, 2.43, 3.58, pouches)
    hd.ammo_pouch(body["left"], 0.18, 7.5, 1.9, 3.58, pouches)


def paint_hip_folio(body, hd, canvas, width, top):
    """Continue a shoulder sling into a map case on the left rear hip."""
    back = body["back"]
    bottom = 11.15
    back.polygon(((0, top), (width - 0.25, top), (width, top + 0.4),
                  (width, bottom - 0.43), (width - 0.5, bottom), (0, bottom)),
                 hd.shade(canvas, -24))
    back.rect((0, top + 0.42, width - 0.32, bottom - 0.37), hd.shade(canvas, -5))
    back.polygon(((0, top), (width - 0.25, top), (width, top + 0.4),
                  (width - 0.24, top + 1.12), (0, top + 1.29)), hd.shade(canvas, 17))
    back.line(((0, top + 0.22), (width - 0.48, top + 0.22)), hd.shade(canvas, 28))
    back.line(((0, top + 1.24), (width - 0.27, top + 1.1)), hd.shade(canvas, -21))
    back.rect((width / 2 - 0.26, top + 0.83, width / 2 + 0.3, bottom - 0.57),
              hd.shade(canvas, -26))
    hd.button(back, width / 2, top + 1.68, "aa9572", 0.25)

    flank = body["left"]
    flank.rect((2.6, top, 4, bottom), hd.shade(canvas, flank.tone - 14))
    flank.rect((2.6, top, 4, top + 1.24), hd.shade(canvas, flank.tone + 13))
    flank.line(((2.6, top + 1.24), (4, top + 1.24)), hd.shade(canvas, flank.tone - 18))


def paint_breeches(leg, spec, hd, *, leather_wraps):
    hd.paint_legs(leg, replace(spec, tall_boots=True))
    for side in SIDES:
        panel = leg[side]
        tone = panel.tone
        panel.polygon(((0.2, 0.55), (1.35, 1.65), (2.1, 3.6), (0.8, 2.55)),
                      hd.shade(spec.trousers, tone + 10))
        panel.line(((3.42, 0), (3.2, 2.65), (2.7, 3.55)),
                   hd.shade(spec.trousers, tone - 16))
        panel.rect((0, 4, 4, 4.5), hd.shade(spec.shoes, tone + 16))
        panel.line(((0.88, 4.8), (0.95, 8.15), (0.77, 10.35)),
                   hd.shade(spec.shoes, tone + 14), 0.45)
        if leather_wraps:
            for y in (6.0, 8.0):
                panel.rect((0, y, 4, y + 0.65), hd.shade(spec.shoes, tone - 17))
                panel.line(((0, y), (4, y)), hd.shade(spec.shoes, tone + 15))
            if side in ("left", "right"):
                hd.button(panel, 2.65, 6.34, "a18b69", 0.27, tone)


def paint_overcoat(parts, spec, hd):
    cloth = spec.cloth
    body = parts["body"]
    for side, panel in body.items():
        panel.fabric(cloth)
        if side in SIDES:
            panel.line(((0, 11.35), (panel.width, 11.35)), hd.shade(cloth, panel.tone - 17))

    front = body["front"]
    front.polygon(((0.45, 0.95), (2.3, 0), (4.9, 3.05), (4.0, 4.3), (1.42, 2.95)),
                  hd.shade(cloth, 17))
    front.polygon(((7.55, 0.95), (5.7, 0), (3.42, 2.85), (4.38, 4.25), (6.65, 2.95)),
                  hd.shade(cloth, 10))
    front.line(((5.75, 0.45), (4.0, 2.82), (4.48, 4.24), (4.48, 11.25)),
               hd.shade(cloth, -18), 0.38)
    for x in (2.05, 5.95):
        for y in (5.25, 7.25, 9.25):
            hd.button(front, x, y, "746956", 0.28)
    for left, right in ((0.65, 2.55), (5.45, 7.35)):
        front.line(((left, 8.12), (right, 7.9)), hd.shade(cloth, -20), 0.35)
        front.line(((left, 7.8), (right, 7.58)), hd.shade(cloth, 13))

    back = body["back"]
    back.line(((0, 0.6), (1.7, 1.38), (6.3, 1.38), (8, 0.6)), hd.shade(cloth, -17))
    back.line(((4, 1.5), (4, 11.25)), hd.shade(cloth, -18))
    back.rect((1.0, 7.2, 7.0, 8.35), hd.shade(cloth, -13))
    back.line(((1.0, 7.2), (7.0, 7.2)), hd.shade(cloth, 11))

    for limb in ("right", "left"):
        arm, leg = parts[f"{limb}_arm"], parts[f"{limb}_leg"]
        hd.paint_arm(arm, cloth, spec.skin)
        hd.paint_legs(leg, spec)
        leg["top"].fabric(cloth)
        for side in SIDES:
            arm[side].line(((0, 8.6), (4, 8.6)), hd.shade(cloth, arm[side].tone + 9))
            panel = leg[side]
            panel.fabric(cloth, stop=4)
            panel.rect((0, 3.65, 4, 4), hd.shade(cloth, panel.tone - 18))
            if side in ("front", "back"):
                # The two coat tails meet at the inner edges of the legs.
                x = 3.65 if (limb, side) in (("right", "front"), ("left", "back")) else 0.35
                panel.line(((x, 0), (x, 3.5)), hd.shade(cloth, panel.tone - 17))


def paint_straw_hat(hat, color, hd):
    """Fit the spec's straw hat into the existing player hat shell."""
    top = hat["top"]
    top.fill(color)
    for inset, light in ((0.5, -15), (1, 10), (2, -13), (2.5, 13)):
        end = 8 - inset
        top.line(((inset, inset), (end, inset), (end, end), (inset, end), (inset, inset)),
                 hd.shade(color, top.tone + light), 0.45)
    for side in SIDES:
        panel = hat[side]
        tone = panel.tone
        panel.rect((0, 0, 8, 8), (0, 0, 0, 0))
        panel.rect((0, 0, 8, 2.25), hd.shade(color, tone - 18))
        panel.polygon(((0.45, 2.25), (1.85, 0.55), (2.65, 0), (5.35, 0),
                       (6.15, 0.55), (7.55, 2.25)), hd.shade(color, tone + 8))
        panel.line(((1.15, 1.65), (6.85, 1.65)), hd.shade(color, tone - 10))
        panel.rect((0, 2.25, 8, 2.75), hd.shade(color, tone + 18))
        panel.rect((0, 2.75, 8, 3), hd.shade(color, tone - 37))


def balu_soldier(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "302923")
    paint_rifleman_kit(parts["body"], hd, "7c684c", "8e7851")


def balu_squad_leader(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "332a22", "stern")
    body = parts["body"]
    hd.shoulder_strap(body, 1.05, 6.4, 8.62, "86714f", 0.72)
    for x, y in ((1.46, 2.0), (2.43, 3.62), (3.49, 5.25), (5.02, 6.88)):
        hd.ammo_pouch(body["front"], x, y, 1.77, 1.78, "88734f", "a89067")
    hd.grenade(body["front"], 1.15, 7.85)
    hd.grenade(body["back"], 4.85, 7.9)


def balu_platoon_leader(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "3c2f26")
    body = parts["body"]
    hd.shoulder_strap(body, 1.15, 6.33, 8.0, "8c7b58", 0.62)
    paint_hip_folio(body, hd, "8b8666", 3.43, 7.65)
    hd.paint_stock_holster(body, parts["right_leg"])


def balu_regiment_commander(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "292522", "stern")
    body = parts["body"]
    hd.shoulder_strap(body, 1.12, 5.9, 7.82, "806043", 0.65)
    paint_hip_folio(body, hd, "78583e", 3.13, 7.9)
    hd.binoculars(body["front"], x=4.45, y=4.42)
    for limb in ("right", "left"):
        paint_breeches(parts[f"{limb}_leg"], spec, hd, leather_wraps=True)
    hd.paint_stock_holster(body, parts["right_leg"])


def balu_division_commander(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "332e2a")
    body = parts["body"]
    # The Sam Browne sling from the base tunic also holds the folio.
    paint_hip_folio(body, hd, "746c56", 3.58, 7.35)
    hd.binoculars(body["front"], y=4.78)
    for limb in ("right", "left"):
        paint_breeches(parts[f"{limb}_leg"], spec, hd, leather_wraps=False)


def balu_army_commander(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "39322e", "stern")
    paint_overcoat(parts, spec, hd)
    body = parts["body"]
    hd.shoulder_strap(body, 7.25, 7.1, 8.73, "5c5141", 0.36)
    paint_hip_folio(body, hd, "645947", 2.63, 8.52)
    hd.binoculars(body["front"], y=4.05)


def n4a_soldier(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "382c24")
    paint_straw_hat(parts["hat"], spec.cap, hd)
    paint_rifleman_kit(parts["body"], hd, "7b6d55", "807457")
    hd.paint_armband(parts["left_sleeve"], N4A_GLYPH, spec.armband_ink, "c8ccbf")


def n4a_captain(parts, spec, hd):
    # The shared company kit has already painted the stock, folio and binoculars.
    hd.paint_head(parts["head"], spec.skin, "292627", "stern")
    hd.paint_armband(parts["left_sleeve"], N4A_GLYPH, spec.armband_ink, "c8ccbf")


HD = {
    "balu_soldier": balu_soldier,
    "balu_squad_leader": balu_squad_leader,
    "balu_platoon_leader": balu_platoon_leader,
    "balu_regiment_commander": balu_regiment_commander,
    "balu_division_commander": balu_division_commander,
    "balu_army_commander": balu_army_commander,
    "n4a_soldier": n4a_soldier,
    "n4a_captain": n4a_captain,
}
