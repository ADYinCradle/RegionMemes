"""Liao Type 13 (Mukden Arsenal), with the raised-front dust cover.

Run this spec with python -I to generate only its own assets and language fragment.
The shared armory generator also discovers SPEC and build as usual.
"""

from pathlib import Path
from runpy import run_path


SPEC = {"registered": False, "gui_scale": .48, "blank_mark": 5}

# Use the same model scale as Zhongzheng and Type 38. The overall length and
# raised-front cover are documented at https://armsofchina.com/firearm/type13/.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -12.10
BUTT = round(MUZZLE + 1250 * UNITS_PER_MM, 3)


def build(g):
    wood = "walnut"
    wrist = [8, 9.12, 11.45]
    toe = [8, 8.18, 13.68]
    body = [
        # One-piece stock: low wrist, raised comb and a sloping underside.
        g.tilted_strip(10.88, 14.92, 8.50, 9.61, 1.79, wood, wrist, 22.5),
        g.tilted_strip(13.38, 20.92, 8.05, 8.93, 2.06, wood, toe, 22.5),
        g.tilted_strip(13.52, 20.87, 7.99, 8.12, 1.78, wood, toe, 22.5),
        *g.rounded_strip(14.44, 15.98, 7.43, 8.91, 1.93, wood),
        *g.rounded_strip(15.81, 17.54, 7.19, 9.20, 2.07, wood),
        *g.rounded_strip(17.38, 19.31, 6.53, 9.30, 2.20, wood),
        *g.rounded_strip(19.15, 20.94, 5.92, 9.30, 2.25, wood),
        *g.rounded_strip(20.34, BUTT - .15, 5.12, 9.24, 2.29, wood),
        *g.rounded_strip(BUTT - .20, BUTT, 5.08, 9.28, 2.32, "blued"),
        # Handguard above a full-length fore-end, with a narrow rear band.
        *g.rounded_strip(-9.17, 12.12, 8.10, 9.78, 1.99, wood),
        *g.rounded_strip(-8.88, 4.25, 9.59, 10.53, 1.70, wood),
        g.strip(-8.67, 4.14, 9.57, 9.72, 1.77, "umber"),
        *g.rounded_strip(MUZZLE, -8.89, 9.69, 10.38, .74, "blued"),
        *g.rounded_strip(-10.65, -8.90, 9.61, 10.46, .85, "blued"),
        *g.rounded_strip(-9.53, -8.79, 8.08, 10.64, 2.13, "blued"),
        *g.rounded_strip(-3.32, -2.84, 8.02, 10.57, 2.14, "blued"),
        g.strip(-10.06, -9.15, 8.50, 8.72, .30, "steel"),
        g.strip(-9.68, -8.93, 7.76, 8.10, .70, "blued"),
        g.strip(-11.51, -10.94, 10.28, 10.53, .66, "steel"),
        g.strip(-11.36, -11.07, 10.49, 11.02, .28, "blued"),
        g.strip(-3.19, -2.87, 7.75, 8.12, .92, "black"),
        g.strip(18.45, 19.15, 6.20, 6.62, .89, "black"),
        # Tangent sight and a broad, stepped dust cover over the receiver.
        g.strip(2.35, 4.58, 10.43, 10.67, 1.22, "blued"),
        g.tilted_strip(2.54, 4.50, 10.59, 10.88, .66, "steel", [8, 10.69, 3.55], -22.5),
        g.strip(4.23, 5.66, 9.54, 10.76, 1.53, "blued"),
        g.strip(5.43, 10.83, 9.48, 10.31, 1.59, "black"),
        *g.rounded_strip(5.62, 10.34, 9.97, 10.95, 1.87, "blued"),
        *g.rounded_strip(5.52, 6.80, 10.15, 11.25, 1.93, "steel"),
        g.strip(6.70, 10.12, 10.13, 10.31, 1.94, "steel"),
        *g.rounded_strip(10.27, 11.28, 9.72, 10.64, 1.35, "blued"),
        g.strip(11.14, 11.51, 9.82, 10.51, 1.00, "steel"),
        # Straight stem and an olive-shaped handle silhouetted at the right.
        g.box([8.72, 9.93, 9.68], [10.10, 10.30, 10.10], "steel"),
        g.strip(9.40, 10.51, 9.78, 10.40, .47, "blued", 10.09),
        g.strip(9.56, 10.35, 9.66, 10.54, .64, "blued", 10.18),
        g.strip(9.71, 10.20, 9.84, 10.37, .21, "steel", 10.52),
        # Close-fitting floorplate and trigger guard.
        g.strip(5.15, 10.88, 7.89, 8.15, 1.40, "blued"),
        g.strip(5.16, 7.76, 7.75, 7.98, 1.32, "inset"),
        *g.guard(8.10, 6.93, 2.74),
        g.tilted_strip(9.37, 9.63, 7.22, 8.04, .26, "steel", [8, 8.04, 9.5], 22.5),
    ]
    extension = [
        g.strip(5.24, 7.75, 6.36, 7.92, 1.45, "inset"),
        g.strip(5.12, 7.87, 6.14, 6.48, 1.58, "brass"),
    ]
    return body, extension, g.optic()


WORKSHOP_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>辽十三式步枪 · 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 151 H629 M627 49 V162"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M22 94 L84 93 Q114 93 127 103 Q139 109 154 101 L194 89 L212 86 L331 86 L344 80 H565 V108 L469 109 L458 112 H316 L291 114 H204 Q177 115 156 121 L86 141 L26 149 Q22 149 22 144 Z"/>
    <path stroke="#72d0d3" d="M34 101 L87 99 Q112 99 125 108 M46 140 L86 134 L155 115 M169 107 L191 98 M351 99 H458 M473 100 H559"/>
    <path stroke="#e7f5f2" d="M29 95 V146 M202 86 V80 H216 L224 72 H292 L298 67 H316 L320 74 H337 L342 77 L387 77 H570 L577 79 H620 V88 H571 L565 90"/>
    <path stroke="#e7f5f2" d="M219 78 H286 M296 73 H314 M336 77 L345 71 L365 72 L373 77 M352 71 L355 66 H360 L364 72"/>
    <path stroke="#e7f5f2" d="M459 77 V110 H468 V77 M563 77 V107 H574 V79 M603 79 L606 71 H611 L615 79 M592 82 H617 M573 100 H587"/>
    <path stroke="#e7f5f2" d="M225 114 V119 Q225 129 235 130 H258 Q271 129 272 114 M245 114 Q243 121 249 125 M277 114 H321"/>
    <path stroke="#72d0d3" d="M239 83 L246 86 M241 89 Q241 85 248 85 Q255 85 256 89 Q255 93 248 93 Q242 93 241 89 Z"/>
    <path stroke="#ebcb81" d="M77 135 Q76 131 81 130 L87 129 Q92 129 92 133 Q92 137 87 138 L81 139 Q78 139 77 135 Z M606 73 H611"/>
    <path stroke="#e37275" d="M259 82 H286 M299 70 H313 M279 110 H304 M352 74 H361"/>
    <path stroke="#83cb93" d="M128 110 L148 105 M436 92 H455 M472 105 H484 M554 105 H561"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="55" y="112" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="278" y="102" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="239" y="40" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="550" y="78" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="441" y="96" width="43.33" height="26.67"/>
  </g>
</svg>
"""


def main():
    path = Path(__file__).resolve()
    generator = run_path(str(path.parents[1] / "armory_assets.py"))
    spec = generator["GunSpec"](path.stem, build=build, **SPEC)
    geometry = generator["Geometry"](generator["material_tiles"]([spec]))
    generator["write_body"](spec, geometry)
    generator["sprite"](spec.name + "_blank", spec.blank_mark)

    drawing = generator["ASSETS"] / "workshop" / f"{spec.name}.svg"
    drawing.parent.mkdir(parents=True, exist_ok=True)
    drawing.write_text(WORKSHOP_SVG, encoding="utf-8", newline="\n")

    key = "item.beatjapgun." + spec.name
    generator["put"](path.parents[3] / "_lang_fragment.json", {
        "zh_cn": {key: "辽十三式步枪", key + "_blank": "辽十三式枪身毛坯"},
        "en_us": {key: "Liao Type 13 Rifle", key + "_blank": "Liao Type 13 Body Blank"},
    })


if __name__ == "__main__":
    main()
