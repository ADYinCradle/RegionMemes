"""Type 96 LMG game assets. Run this file to regenerate only this gun."""

import json
from pathlib import Path
from runpy import run_path


SPEC = {"gui_scale": .49, "blank_mark": 5, "registered": False}

# AWM REL44943: 1054 mm overall. Use the Zhongzheng/Type 38 world scale.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -6.65
BUTT = round(MUZZLE + 1054 * UNITS_PER_MM, 3)


def bipod(g):
    parts = []
    for x, angle in ((6.94, -22.5), (9.06, 22.5)):
        rotation = {"origin": [x, 8.21, -3.47], "axis": "z", "angle": angle}
        parts.extend([
            g.box([x - .51, 7.54, -3.97], [x + .51, 8.71, -2.92], "blued"),
            g.box([x - .31, -.23, -3.72], [x + .31, 8.24, -3.19], "steel", rotation),
            g.box([x - .24, -.10, -3.81], [x + .24, 3.14, -3.10], "blued", rotation),
            g.box([x - .55, -.52, -4.66], [x + .55, .04, -2.96], "blued", rotation),
        ])
    return parts


SPEC["bipod"] = bipod


def build(g):
    body = [
        *g.stock(14.0, BUTT - .11, 5.65, 9.45, "walnut"),
        g.strip(12.75, 15.02, 8.36, 9.97, 1.77, "blued"),
        *g.rounded_strip(4.45, 13.35, 8.30, 11.03, 2.27, "blued"),
        g.strip(5.05, 12.95, 8.46, 9.11, 2.14, "steel"),
        g.strip(7.40, 11.26, 9.48, 10.39, .11, "inset", 9.15),
        g.strip(10.72, 12.20, 9.78, 10.19, .55, "edge", 9.38),
        g.strip(11.72, 12.37, 9.49, 10.46, .63, "blued", 9.53),
        # Separate wooden pistol grip and trigger bow.
        g.tilted_strip(12.17, 13.91, 5.02, 8.75, 1.60, "walnut", [8, 8.72, 13.0], -22.5),
        g.tilted_strip(12.35, 13.86, 4.90, 5.35, 1.43, "umber", [8, 8.72, 13.0], -22.5),
        *g.guard(9.78, 6.92, 2.68),
        g.tilted_strip(10.90, 11.21, 7.26, 8.54, .35, "steel", [8, 8.53, 11.11], 22.5),
        # Short plain muzzle section, forward block and low bayonet lug.
        *g.rounded_strip(MUZZLE, 5.45, 9.54, 10.55, 1.02, "blued"),
        g.strip(MUZZLE + .02, MUZZLE + .23, 9.57, 10.51, 1.04, "steel"),
        *g.rounded_strip(-4.28, -2.58, 8.23, 10.61, 1.65, "blued"),
        g.strip(-4.63, -3.47, 7.92, 8.47, .89, "steel"),
        g.strip(-4.95, -4.28, 7.83, 8.13, .58, "blued"),
        g.strip(-3.90, 5.02, 8.45, 9.14, .80, "black"),
        # Offset iron sights and handle with a timber grip.
        g.strip(-4.21, -3.51, 10.43, 10.81, .98, "steel", 7.61),
        g.strip(-4.02, -3.69, 10.74, 11.28, .34, "blued", 7.28),
        g.strip(11.17, 12.39, 10.67, 11.32, .70, "steel", 6.84),
        g.strip(11.74, 12.18, 11.24, 11.83, .62, "blued", 6.80),
        g.strip(3.64, 4.53, 10.58, 11.48, .59, "steel"),
        g.tilted_strip(3.91, 4.49, 11.15, 12.72, .53, "blued", [8, 11.15, 4.22], 22.5),
        *g.rounded_strip(1.42, 4.34, 12.36, 13.29, .96, "walnut"),
        g.strip(4.25, 4.68, 12.39, 13.22, .80, "blued"),
        # Magazine well and the collar shared by the two bipod legs.
        g.strip(5.09, 9.33, 10.75, 11.50, 1.45, "steel"),
        g.strip(-3.91, -2.89, 8.04, 8.83, 2.55, "steel"),
    ]

    # Alternating broad fin faces and dark valleys read in both preview views.
    for index in range(13):
        z = round(-2.51 + index * .52, 2)
        body.extend(g.rounded_strip(z, z + .23, 9.04, 11.03, 1.93, "steel"))
    body.extend(g.rounded_strip(4.13, 4.65, 9.07, 11.02, 1.91, "blued"))

    # The upper magazine bends toward the muzzle. Overlap the angled cuboids
    # at their joints to keep a continuous silhouette.
    body.extend([
        g.strip(5.42, 8.96, 11.39, 13.82, 1.10, "blued"),
        g.tilted_strip(5.46, 8.93, 13.29, 16.16, 1.10, "blued", [8, 13.36, 7.19], -22.5),
        g.tilted_strip(4.60, 8.02, 15.38, 17.35, 1.09, "blued", [8, 15.53, 6.31], -45),
        g.tilted_strip(4.56, 8.06, 17.26, 17.53, 1.17, "steel", [8, 15.53, 6.31], -45),
        g.strip(5.85, 6.19, 11.74, 13.50, .08, "inset", 8.56),
        g.tilted_strip(5.89, 6.23, 13.30, 15.86, .08, "inset", [8, 13.36, 7.19], -22.5, 8.56),
        g.tilted_strip(5.03, 5.37, 15.60, 17.21, .08, "inset", [8, 15.53, 6.31], -45, 8.55),
    ])

    body.extend(bipod(g))

    extension = [
        g.tilted_strip(4.60, 8.02, 17.46, 18.68, 1.08, "blued", [8, 15.53, 6.31], -45),
        g.tilted_strip(4.53, 8.09, 18.58, 18.91, 1.20, "steel", [8, 15.53, 6.31], -45),
    ]
    optic = [
        g.strip(6.01, 6.66, 9.40, 11.03, 1.26, "steel", 6.36),
        g.strip(10.09, 10.72, 9.42, 11.03, 1.22, "steel", 6.36),
        g.strip(5.66, 10.95, 10.87, 11.82, .96, "black", 5.95),
        *[g.strip(front, back, 10.67, 12.02, 1.30, "blued", 5.95)
          for front, back in ((5.41, 6.35), (10.63, 11.26))],
        g.strip(5.36, 5.45, 10.83, 11.86, 1.01, "glass", 5.95),
        g.strip(11.21, 11.29, 10.87, 11.82, .94, "glass", 5.95),
    ]
    return body, extension, optic


def workshop_svg():
    fins = " ".join(f"M{x} 81 v32 h4 V81" for x in range(377, 510, 11))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>九六式轻机枪 · 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 173 H629 M627 61 V182"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M20 107 Q53 102 91 104 L121 108 L148 119 L171 113 L193 101 H207 V117 L177 126 L51 155 L22 157 Z M27 109 L30 153 M45 145 L147 122"/>
    <path stroke="#72d0d3" d="M204 116 L177 157 Q179 163 188 164 L209 164 L239 117 M187 153 L205 127 M237 114 L234 121 Q238 133 251 133 H267 Q275 133 280 116 M253 115 Q249 122 255 127"/>
    <path stroke="#e7f5f2" d="M191 102 V92 L207 86 H356 L370 91 V110 L355 117 H196 V107 M208 96 H347 M218 111 H335 M209 86 L215 78 H228 L234 86 M219 77 V71 H225 V77"/>
    <path stroke="#72d0d3" d="M278 86 V77 H353 V86 M287 77 L284 60 Q282 38 310 19 L371 31 Q344 52 343 63 V77 M293 57 Q298 41 321 25 M304 75 L301 59 Q303 50 312 43 M339 67 Q342 48 359 37"/>
    <path stroke="#e7f5f2" d="M306 23 L310 19 L371 31 L365 36 L305 25 M368 93 H510 L520 89 H612 L621 91 V101 H522 L512 104 H368 M585 90 V85 H589 L592 77 H596 L599 90 M616 90 V101"/>
    <path stroke="#e7f5f2" d="{fins} M510 84 H518 V113 H510 M367 111 H507"/>
    <path stroke="#72d0d3" d="M373 81 L370 72 L364 67 V62 H413 L419 66 L414 72 H377 L382 80 M379 67 H408"/>
    <path stroke="#e7f5f2" d="M519 103 V112 H534 V119 H540 V114 H553 V108 H544 V101 M510 112 H521 V122 H511 Z M519 122 L517 168 H533 V174 H506 V169 H511 L512 122 M511 130 H517 M511 156 H518"/>
    <path stroke="#ebcb81" d="M64 131 Q63 126 69 124 L79 122 Q84 122 84 127 Q84 132 79 133 L69 135 Q64 136 64 131 Z M591 81 H598"/>
    <path stroke="#e37275" d="M241 92 H258 M280 80 H305 M375 84 H396 M526 113 H536"/>
    <path stroke="#83cb93" d="M117 114 L141 123 M304 104 H341 M457 116 H505"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="52" y="106" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="333" y="11" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="216" y="62" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="523" y="96" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="472" y="91" width="43.33" height="26.67"/>
  </g>
</svg>
"""


def main():
    # The full generator also rewrites the workshop and registered recipes.
    # Use its asset writers without invoking those unrelated steps.
    tools_dir = Path(__file__).resolve().parents[1]
    generator = run_path(str(tools_dir / "armory_assets.py"))
    spec = generator["GunSpec"]("type_96_lmg", build=build, **SPEC)
    geometry = generator["Geometry"](generator["BASE_TILES"])
    generator["write_body"](spec, geometry)
    generator["sprite"](spec.name + "_blank", spec.blank_mark)

    assets = generator["ASSETS"]
    (assets / "workshop/type_96_lmg.svg").write_text(workshop_svg(), encoding="utf-8", newline="\n")

    language = {
        "zh_cn": {
            "item.beatjapgun.type_96_lmg": "九六式轻机枪",
            "item.beatjapgun.type_96_lmg_blank": "九六式轻机枪枪身毛坯",
        },
        "en_us": {
            "item.beatjapgun.type_96_lmg": "Type 96 Light Machine Gun",
            "item.beatjapgun.type_96_lmg_blank": "Type 96 Light Machine Gun Body Blank",
        },
    }
    (tools_dir.parents[1] / "_lang_fragment.json").write_text(
        json.dumps(language, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
