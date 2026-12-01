"""Hanyang 88 (Nationalist and Communist factions), sleeved-barrel depiction."""

from pathlib import Path
from runpy import run_path


SPEC = {"registered": False, "gui_scale": .48, "blank_mark": 5}

# Use the same scale as Zhongzheng and Type 38. Te Papa DM000453 is 1246 mm long.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -12.0
BUTT = round(MUZZLE + 1246 * UNITS_PER_MM, 3)


def build(g):
    wood = "walnut"
    body = [
        # One-piece stock and low fore-end leave the jacket exposed above the wood.
        *g.stock(11.10, BUTT - .11, 5.45, 9.20, wood),
        *g.rounded_strip(-6.16, 3.70, 8.12, 9.48, 1.65, wood),
        *g.rounded_strip(3.66, 12.88, 8.03, 9.65, 1.96, wood),
        # Long metal jacket, with a small central muzzle and a contrasting end collar.
        *g.rounded_strip(-11.79, 7.12, 9.38, 10.73, 1.23, "blued"),
        *g.rounded_strip(-11.83, -11.48, 9.33, 10.78, 1.29, "steel"),
        g.strip(MUZZLE, -11.82, 9.78, 10.32, .56, "black"),
        g.strip(-10.94, -10.31, 10.64, 10.87, .74, "steel"),
        g.strip(-10.79, -10.48, 10.85, 11.30, .35, "blued"),
        # Front and rear bands and the visible clearing rod tip.
        g.strip(-6.41, -5.64, 8.04, 10.82, 1.84, "blued"),
        g.strip(-5.43, -5.04, 7.77, 8.16, .62, "steel"),
        g.strip(-7.13, -6.13, 8.34, 8.56, .25, "steel"),
        g.strip(-1.45, -.79, 8.00, 10.79, 1.83, "blued"),
        g.strip(-1.31, -.88, 7.68, 8.03, .72, "steel"),
        # Low folded rear sight and the round receiver collar.
        g.strip(1.83, 4.26, 10.67, 10.97, .91, "blued"),
        g.strip(2.20, 4.13, 10.95, 11.17, .60, "steel"),
        g.strip(3.80, 4.18, 11.12, 11.43, .74, "blued"),
        *g.rounded_strip(6.76, 7.74, 9.31, 11.03, 1.72, "steel"),
        g.strip(7.52, 11.74, 9.34, 10.17, 1.65, "blued"),
        g.strip(7.68, 9.73, 10.13, 10.62, .64, "steel"),
        *g.rounded_strip(9.72, 10.65, 9.40, 10.92, 1.63, "blued"),
        *g.rounded_strip(10.62, 11.79, 9.61, 10.76, 1.28, "steel"),
        g.strip(11.60, 12.05, 10.20, 10.84, .48, "blued"),
        # Straight right-side bolt stem and rounded knob.
        g.box([8.43, 9.98, 10.28], [10.40, 10.34, 10.70], "steel",
              {"origin": [8.50, 10.16, 10.49], "axis": "z", "angle": -22.5}),
        g.strip(10.10, 10.88, 9.11, 9.77, .73, "blued", 10.30),
        g.strip(10.21, 10.77, 9.03, 9.85, .50, "blued", 10.30),
        # Fixed five-round magazine projects ahead of the trigger bow.
        g.strip(6.36, 8.89, 6.70, 8.18, 1.28, "inset"),
        g.strip(6.59, 8.72, 6.48, 6.73, 1.09, "blued"),
        g.strip(6.17, 11.69, 7.94, 8.19, 1.45, "blued"),
        *g.guard(8.83, 6.65, 2.72),
        g.tilted_strip(10.02, 10.29, 6.98, 8.04, .28, "steel", [8, 8, 10.17], 22.5),
        g.strip(17.80, 18.48, 5.77, 6.11, .89, "steel"),
    ]
    extension = [
        g.strip(6.45, 8.81, 5.81, 6.73, 1.42, "inset"),
        g.strip(6.39, 8.85, 5.59, 5.85, 1.53, "brass"),
    ]
    optic = [g.strip(4.30, 4.95, 10.64, 10.93, .65, "steel"), *g.optic()]
    return body, extension, optic


WORKSHOP_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>汉阳造 · 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 151 H629 M627 48 V162"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M20 83 Q40 81 73 80 H113 Q131 81 150 95 Q168 107 184 99 L212 86 L242 79 L265 80 H377 L398 81 H509 L518 84 V99 L507 102 H399 L370 104 H224 Q209 107 190 116 L63 143 L23 147 Q20 147 20 142 Z"/>
    <path stroke="#72d0d3" d="M32 91 L109 87 Q132 90 147 101 M69 133 L182 109 M309 96 H368 M408 95 H482"/>
    <path stroke="#e7f5f2" d="M28 82 L29 144 L24 147 M202 90 L212 82 V73 L222 72 L224 65 H239 L244 70 H268 L271 63 H288 L292 69 H613 V85 H519 M613 71 H621 V82 H613 M295 75 H609"/>
    <path stroke="#e7f5f2" d="M228 70 H237 M248 74 H267 M275 65 V79 M287 65 V79 M390 70 V104 H401 V70 M504 70 V102 H517 V70 M520 92 H535"/>
    <path stroke="#e7f5f2" d="M337 69 L342 63 H376 L383 69 M343 63 L349 59 H367 L371 63 M590 69 L594 64 H598 L600 57 H605 L608 66 L611 69"/>
    <path stroke="#e7f5f2" d="M259 104 V121 L264 126 H291 L297 122 V104 M264 120 H290 M218 105 V116 Q218 127 229 127 H247 Q257 127 259 116 V104 M233 104 Q231 115 238 121"/>
    <path stroke="#72d0d3" d="M242 73 L235 87 M228 91 Q228 85 234 85 Q240 85 240 91 Q240 97 234 97 Q228 97 228 91 Z"/>
    <path stroke="#ebcb81" d="M67 122 Q66 117 71 116 L81 114 Q86 114 87 119 Q87 123 82 124 L72 126 Q67 126 67 122 Z M600 59 H605"/>
    <path stroke="#e37275" d="M251 77 H264 M345 65 H368 M265 110 H290 M223 107 H229"/>
    <path stroke="#83cb93" d="M120 93 L136 100 M402 89 H428 M507 97 H514"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="57" y="109" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="257" y="115" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="234" y="33" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="506" y="67" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="382" y="83" width="43.33" height="26.67"/>
  </g>
</svg>
"""


if __name__ == "__main__":
    # The full generator rewrites shared assets and data. Reuse its gun writers here.
    spec_path = Path(__file__).resolve()
    armory = run_path(str(spec_path.parents[1] / "armory_assets.py"))
    name = spec_path.stem
    spec = armory["GunSpec"](name, build=build, **SPEC)
    armory["write_body"](spec, armory["Geometry"](armory["BASE_TILES"]))
    armory["sprite"](name + "_blank", spec.blank_mark)
    drawing = armory["ASSETS"] / "workshop" / (name + ".svg")
    drawing.write_text(WORKSHOP_SVG, encoding="utf-8", newline="\n")
    armory["put"](spec_path.parents[3] / "_lang_fragment.json", {
        "zh_cn": {
            "item.beatjapgun.hanyang_88": "汉阳造（八八式步枪）",
            "item.beatjapgun.hanyang_88_blank": "汉阳造枪身毛坯",
        },
        "en_us": {
            "item.beatjapgun.hanyang_88": "Hanyang 88 Rifle",
            "item.beatjapgun.hanyang_88_blank": "Hanyang 88 Body Blank",
        },
    })
