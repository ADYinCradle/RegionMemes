"""ZB vz.26 exterior assets for the Nationalist faction (7.92 mm Mauser)."""

SPEC = {
    "registered": False,
    "gui_scale": .47,
    "blank_mark": 5,
}

# Use the Zhongzheng and Type 38 scale for the 1165 mm overall length.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -8.2
BUTT = round(MUZZLE + 1165 * UNITS_PER_MM, 3)


def bipod(g):
    parts = []
    for x in (6.95, 9.05):
        # Both legs are stowed aft. Raised cuffs mark the feet and hinge.
        parts.extend([
            g.strip(-4.66, -3.81, 7.46, 8.50, .56, "steel", x),
            g.strip(-4.11, -.78, 7.15, 7.70, .36, "blued", x),
            g.strip(-1.04, 1.46, 7.18, 7.64, .49, "steel", x),
            g.strip(1.33, 1.96, 7.04, 7.75, .63, "blued", x),
        ])
    return parts


SPEC["bipod"] = bipod


def build(g):
    body = [
        # Stepped flare, recessed muzzle face, and barrel.
        g.strip(MUZZLE, -7.76, 9.09, 9.43, 1.62, "steel"),
        g.strip(MUZZLE, -7.76, 10.51, 10.85, 1.62, "blued"),
        g.strip(MUZZLE, -7.76, 9.43, 10.51, .29, "steel", 7.335),
        g.strip(MUZZLE, -7.76, 9.43, 10.51, .29, "blued", 8.665),
        g.strip(-8.06, -7.69, 9.39, 10.55, 1.12, "black"),
        g.strip(-7.76, -7.41, 9.22, 10.72, 1.38, "blued"),
        g.strip(-7.41, -7.06, 9.35, 10.59, 1.14, "blued"),
        g.strip(-7.06, -6.74, 9.48, 10.46, .93, "steel"),
        *g.rounded_strip(-6.74, 7.53, 9.54, 10.40, .92, "blued"),
        # Front sight and the slender tube beneath the finned barrel.
        g.strip(-5.83, -4.84, 9.48, 10.63, 1.14, "blued"),
        g.strip(-5.60, -5.06, 10.61, 10.84, .86, "steel"),
        g.strip(-5.53, -5.13, 10.81, 11.21, .34, "blued"),
        g.strip(-4.78, -3.93, 7.92, 10.60, 1.47, "blued"),
        *g.rounded_strip(-4.56, 7.12, 7.94, 8.83, 1.02, "blued"),
        g.strip(3.36, 7.16, 7.68, 8.97, 1.48, "inset"),
        # Receiver, offset rear sight, and side relief.
        *g.rounded_strip(6.62, 16.22, 7.28, 10.19, 2.12, "blued"),
        g.strip(6.84, 8.02, 7.57, 11.01, 2.03, "steel"),
        g.strip(8.02, 10.60, 10.13, 10.99, 1.83, "blued"),
        g.strip(10.50, 10.90, 10.14, 10.88, 1.96, "steel"),
        g.strip(10.96, 15.84, 7.76, 9.75, .16, "inset", 9.07),
        g.strip(11.22, 14.68, 8.45, 8.79, .17, "black", 9.16),
        g.strip(13.89, 14.60, 8.36, 9.04, .48, "steel", 9.37),
        g.strip(11.81, 13.53, 10.09, 10.54, .70, "steel", 7.13),
        g.strip(12.41, 13.10, 10.44, 11.04, .48, "blued", 7.13),
        g.strip(14.97, 15.47, 9.36, 9.85, .26, "edge", 6.93),
        # Top-inserted magazine, with a slight forward sweep at the upper end.
        g.strip(7.48, 10.42, 10.79, 12.51, 1.26, "blued"),
        g.strip(7.36, 10.28, 12.36, 13.83, 1.26, "blued"),
        g.strip(7.13, 10.01, 13.70, 15.28, 1.26, "blued"),
        g.strip(6.98, 10.05, 15.19, 15.49, 1.44, "steel"),
        # Carrying loop with a wooden handle, canted above the rear fins.
        g.tilted_strip(3.93, 4.47, 10.23, 12.16, .46, "steel", [8, 10.31, 4.20], 22.5, 8.13),
        g.strip(3.94, 6.20, 11.97, 12.35, .48, "blued", 8.13),
        *g.rounded_strip(3.83, 5.86, 11.86, 12.56, .84, "walnut"),
        # Trigger guard, palm swell, and wrist into the wooden buttstock.
        *g.guard(10.62, 6.18, 2.39),
        g.tilted_strip(11.94, 12.31, 6.35, 7.48, .31, "steel", [8, 7.46, 12.12], 22.5),
        g.tilted_strip(13.02, 14.80, 4.81, 7.52, 1.30, "walnut", [8, 7.45, 13.91], -22.5),
        g.tilted_strip(13.19, 14.70, 5.13, 7.23, 1.53, "walnut", [8, 7.45, 13.91], -22.5),
        g.strip(15.82, 16.83, 7.52, 9.75, 1.91, "steel"),
        *g.rounded_strip(16.47, 19.15, 7.57, 9.57, 1.82, "walnut"),
        *g.rounded_strip(18.58, 20.20, 7.01, 9.56, 2.03, "walnut"),
        *g.rounded_strip(19.91, 21.77, 6.48, 9.61, 2.14, "walnut"),
        *g.rounded_strip(21.56, BUTT - .20, 5.91, 9.68, 2.23, "walnut"),
        *g.rounded_strip(BUTT - .21, BUTT, 5.83, 9.72, 2.24, "blued"),
        g.strip(22.49, 23.18, 5.76, 6.11, .86, "steel"),
    ]

    # Alternating fins and grooves remain legible at the common rifle scale.
    for index in range(22):
        front = round(-3.71 + index * .45, 2)
        body.extend(g.rounded_strip(front, round(front + .19, 2), 9.17, 10.77, 1.57, "steel"))

    body.extend(bipod(g))

    for side in (-1, 1):
        x = 8 + side * .64
        for front, back, bottom, top in (
            (9.19, 9.49, 11.19, 12.55),
            (9.10, 9.40, 12.54, 13.86),
            (8.89, 9.19, 13.83, 15.13),
        ):
            body.append(g.strip(front, back, bottom, top, .09, "inset", x))

    extension = [
        g.strip(6.96, 9.87, 15.35, 16.40, 1.29, "blued"),
        g.strip(6.70, 9.60, 16.29, 17.38, 1.29, "blued"),
        g.strip(6.59, 9.68, 17.27, 17.57, 1.45, "steel"),
    ]
    # Keep the optic on the left so the top magazine and handle stay clear.
    optic_x = 6.06
    optic = [
        g.strip(7.14, 7.71, 9.20, 10.53, 1.44, "steel", 6.69),
        g.strip(11.61, 12.24, 9.26, 10.53, 1.44, "steel", 6.69),
        g.strip(7.25, 7.79, 10.45, 11.62, .65, "blued", optic_x),
        g.strip(11.68, 12.20, 10.45, 11.62, .65, "blued", optic_x),
        g.strip(6.48, 13.72, 11.23, 12.27, 1.04, "black", optic_x),
        g.strip(5.91, 7.02, 11.00, 12.50, 1.39, "blued", optic_x),
        g.strip(5.86, 5.92, 11.15, 12.35, 1.10, "glass", optic_x),
        g.strip(13.14, 13.83, 11.08, 12.42, 1.23, "blued", optic_x),
        g.strip(13.81, 13.87, 11.21, 12.29, .96, "glass", optic_x),
    ]
    return body, extension, optic


def workshop_svg():
    # Butt at left and muzzle at right, matching the existing workshop drawings.
    fins = " ".join(f"M{362 + i * 8.35:.2f} 80 V99" for i in range(22))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>捷克式轻机枪 · 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 151 H629 M627 49 V162"/>
  </g>
  <g id="body">
    <!-- Walnut furniture and trigger bow -->
    <path stroke="#72d0d3" d="M22 93 Q47 93 68 94 L158 95 V121 Q128 119 103 126 L37 141 L22 143 Z M205 120 L230 120 Q233 124 231 132 L222 153 Q220 158 214 158 L195 154 Q190 153 193 148 Z"/>
    <path stroke="#72d0d3" d="M37 102 Q72 100 103 102 L145 102 M37 131 L99 117 Q124 111 145 112 M210 128 L201 149"/>
    <path stroke="#e7f5f2" d="M30 93 V141 M148 95 H165 V121 H148 M225 120 V131 Q225 138 235 138 H259 Q270 138 270 128 V119 M243 119 Q241 128 247 132"/>
    <!-- Receiver and tall, subtly swept top magazine -->
    <path stroke="#e7f5f2" d="M163 91 L172 86 H270 L286 77 H337 L345 86 V105 L333 117 L283 123 H163 Z M272 77 L279 45 Q282 30 288 20 H343 Q336 40 334 54 L330 76 Z M286 24 H341 M285 79 H334 M174 115 H277"/>
    <path stroke="#72d0d3" d="M182 94 H260 V110 H182 Z M196 104 H249 M226 101 H241 V107 H226 Z M294 31 Q287 52 285 69 M306 31 Q300 51 298 68"/>
    <path stroke="#e7f5f2" d="M224 85 V79 H231 L233 74 H244 L247 85"/>
    <!-- Carrying handle, barrel ribs, muzzle and folded bipod -->
    <path stroke="#e7f5f2" d="M351 81 L362 65 L369 65 L363 81 M351 86 H550 L559 80 H570 L575 85 H590 L606 78 H620 V101 H606 L590 94 H575 L570 99 H552 L546 92 H352 M571 79 L572 74 H577 L579 79 M609 82 V97 M584 88 H597"/>
    <path stroke="#72d0d3" d="M342 100 L351 96 H545 L554 98 V112 H345 Z M347 106 H541 M547 108 H557 V120 H545 L449 123 H430 V116 L538 114 Z M432 119 H445 M541 117 H549"/>
    <path stroke="#72d0d3" stroke-width="1.8" d="{fins}"/>
    <path stroke="#72d0d3" d="M354 57 Q354 54 358 54 H391 Q396 54 396 58 V63 Q396 66 392 66 H357 Q354 66 354 63 Z M362 59 H388"/>
    <path stroke="#ebcb81" d="M40 128 V134 L48 137 L56 133 V128 Z M575 75 H577 M550 111 H554"/>
    <path stroke="#e37275" d="M272 85 H285 M295 78 H324 M243 118 H263"/>
    <path stroke="#83cb93" d="M355 61 H364 M449 119 H475 M535 107 H545 M105 120 L124 116"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="51" y="101" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="291" y="5" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="214" y="61" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="548" y="78" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="433" y="101" width="43.33" height="26.67"/>
  </g>
</svg>
"""


def main():
    """Regenerate this gun only, using the shared generator and base atlas."""
    from pathlib import Path
    from runpy import run_path

    tools = Path(__file__).resolve().parents[1]
    generator = run_path(str(tools / "armory_assets.py"))
    name = Path(__file__).stem
    spec = generator["GunSpec"](name, build=build, **SPEC)
    generator["write_body"](spec, generator["Geometry"](generator["BASE_TILES"]))
    generator["sprite"](name + "_blank", spec.blank_mark)

    svg = generator["ASSETS"] / "workshop" / f"{name}.svg"
    svg.write_text(workshop_svg(), encoding="utf-8", newline="\n")
    generator["put"](tools.parents[1] / "_lang_fragment.json", {
        "zh_cn": {
            "item.beatjapgun.czech_zb26": "捷克式轻机枪",
            "item.beatjapgun.czech_zb26_blank": "捷克式轻机枪枪身毛坯",
        },
        "en_us": {
            "item.beatjapgun.czech_zb26": "ZB vz.26 Light Machine Gun",
            "item.beatjapgun.czech_zb26_blank": "ZB vz.26 Body Blank",
        },
    })


if __name__ == "__main__":
    main()
