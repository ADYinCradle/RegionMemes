"""Exterior game model and workshop line art for the .45 ACP Thompson M1928."""

SPEC = {
    "registered": False,
    "gui_scale": .63,
    "blank_mark": 5,
}

# Use the same scale as the Type 38 and Zhongzheng. The stock-on silhouette
# is roughly 86 cm long, including the compensator.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -8.58
BUTT = round(MUZZLE + 860 * UNITS_PER_MM, 3)


def build(g):
    body = [
        # Dropped walnut stock and its dark buttplate.
        *g.stock(7.81, BUTT - .11, 5.16, 8.74, "walnut"),
        g.strip(7.65, 8.87, 8.25, 8.86, 1.65, "blued"),
        # Finned barrel and Cutts compensator, with dark markings between ribs.
        *g.rounded_strip(-7.42, -.20, 10.00, 10.70, .76, "blued"),
        *g.rounded_strip(MUZZLE, -7.14, 9.78, 10.90, 1.14, "blued"),
        g.strip(MUZZLE, MUZZLE + .17, 10.01, 10.66, .64, "black"),
        g.strip(-8.32, -7.23, 10.73, 10.88, .73, "black"),
        g.strip(-7.92, -7.43, 10.88, 11.03, .58, "blued"),
        g.strip(-7.77, -7.52, 11.03, 11.39, .24, "steel"),
        # Squared receiver, lower frame, ejection port and top cocking knob.
        g.strip(-.34, 8.64, 9.05, 10.88, 1.65, "blued"),
        g.strip(-.28, 8.53, 8.54, 9.06, 1.48, "blued"),
        g.strip(-.25, 8.56, 10.80, 10.91, 1.56, "steel"),
        g.strip(.32, 2.20, 9.67, 10.29, .08, "black", 8.84),
        g.strip(.37, 2.30, 9.56, 9.68, .10, "steel", 8.84),
        g.strip(2.40, 4.12, 10.89, 10.93, .41, "black"),
        g.strip(2.61, 2.92, 10.90, 11.26, .36, "steel"),
        *g.rounded_strip(2.36, 3.15, 11.23, 11.65, .76, "blued"),
        # Folded rear sight on its stepped base.
        g.strip(7.38, 8.48, 10.88, 11.06, 1.23, "blued"),
        g.strip(7.55, 8.22, 11.04, 11.20, .69, "steel"),
        *g.ring(7.76, 10.72, .95),
        # Two lever silhouettes on the left and a steel foregrip mount.
        g.strip(3.50, 3.93, 8.78, 9.20, .16, "steel", 7.23),
        g.strip(4.34, 4.79, 8.79, 9.26, .16, "blued", 7.23),
        g.strip(-4.71, .03, 9.41, 10.06, .85, "blued"),
        # Sculpted vertical foregrip and swept rear pistol grip.
        g.strip(-4.89, -2.20, 8.82, 9.47, 1.34, "walnut"),
        g.strip(-4.69, -2.22, 8.14, 8.83, 1.22, "walnut"),
        g.strip(-4.41, -2.28, 7.50, 8.15, 1.16, "walnut"),
        g.strip(-4.31, -2.26, 6.83, 7.51, 1.22, "walnut"),
        g.strip(-4.49, -2.23, 6.19, 6.84, 1.33, "walnut"),
        *g.rounded_strip(-4.61, -2.27, 5.74, 6.20, 1.40, "walnut"),
        g.strip(4.76, 6.99, 7.71, 8.58, 1.42, "walnut"),
        g.tilted_strip(4.96, 7.07, 5.0, 8.05, 1.42, "walnut", [8, 8.0, 5.94], -22.5),
        g.tilted_strip(5.11, 6.93, 4.92, 5.24, 1.32, "umber", [8, 8.0, 5.94], -22.5),
        *g.guard(2.43, 7.18, 2.64),
        g.tilted_strip(3.86, 4.11, 7.49, 8.58, .27, "steel", [8, 8.52, 3.96], 22.5),
        g.strip(13.25, 13.80, 5.98, 6.29, .70, "steel"),
        # Straight magazine, enclosed by the drum shell when its layer is on.
        g.strip(.09, 1.83, 5.26, 8.55, .85, "blued"),
        g.strip(.24, .43, 5.43, 8.25, .90, "inset"),
        g.strip(1.48, 1.70, 5.43, 8.25, .89, "steel"),
        g.strip(.04, 1.89, 5.15, 5.37, .97, "steel"),
    ]
    for i in range(13):
        z = round(-4.93 + i * .345, 3)
        body.extend(g.rounded_strip(z, round(z + .155, 3), 9.78, 10.91, 1.13, "steel"))
    for z in (-8.27, -7.78, -7.29):
        body.append(g.strip(z, z + .14, 10.79, 10.93, 1.04, "blued"))

    # Wider than the stick magazine in every occupied row, so enabling the
    # existing composite layer gives one clean 50-round drum silhouette.
    extension = []
    for bottom, top, half_length, width in (
        (4.65, 4.86, .68, 1.77), (4.86, 5.10, 1.25, 1.96),
        (5.10, 5.41, 1.58, 2.05), (5.41, 5.80, 1.81, 2.10),
        (5.80, 6.24, 2.01, 2.13), (6.24, 7.56, 2.16, 2.16),
        (7.56, 8.03, 2.01, 2.13), (8.03, 8.43, 1.81, 2.10),
        (8.43, 8.70, 1.57, 2.05), (8.70, 8.96, 1.23, 1.96),
    ):
        extension.append(g.strip(round(.96 - half_length, 2), round(.96 + half_length, 2),
                                 bottom, top, width, "blued"))
    for x in (6.89, 9.11):
        extension.extend([
            g.strip(-.23, 2.15, 5.99, 7.65, .14, "inset", x),
            g.strip(.19, 1.73, 5.67, 7.98, .14, "inset", x),
            g.strip(.55, 1.39, 6.43, 7.25, .25, "steel", x),
            g.strip(.80, 1.14, 6.29, 7.40, .31, "blued", x),
        ])
    return body, extension, g.optic()


def workshop_svg():
    fins = " ".join(f"M{x} 60 V81" for x in range(417, 511, 8))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>汤姆逊冲锋枪（M1928）· 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M21 165 H620 M618 34 V173"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M45 100 Q68 96 96 98 Q127 99 149 110 L193 104 L212 91 L224 98 L213 113 Q199 120 175 125 L72 156 L49 158 Q45 158 45 153 Z M55 101 V153 M66 111 Q112 103 143 117 M79 145 L170 122"/>
    <path stroke="#e7f5f2" d="M191 58 H393 V87 L386 97 H196 L191 89 Z M194 64 H391 M194 88 H388 M198 97 L211 100 M367 70 H384 V79 H361 V73 Z"/>
    <path stroke="#e7f5f2" d="M393 65 H551 M393 77 H551 M552 59 H588 L594 63 V80 L589 84 H550 V62 Z M561 63 H566 M571 63 H576 M581 63 H586 M550 69 H593 M566 58 L569 51 H578 L581 58"/>
    <path stroke="#72d0d3" d="M412 59 H512 M412 82 H512 {fins} M407 83 L500 84 L501 94 H410"/>
    <path stroke="#72d0d3" d="M432 92 H492 L492 101 Q480 107 480 117 Q479 126 485 133 L489 147 Q487 151 480 151 H439 L435 145 L438 130 Q442 109 432 98 Z M447 100 Q454 121 446 141 M476 106 Q469 114 472 126"/>
    <path stroke="#72d0d3" d="M224 97 H274 L271 107 L246 160 Q241 164 235 162 L208 154 Q203 151 207 144 L226 107 Z M230 105 Q218 130 213 149 M252 114 L235 151"/>
    <path stroke="#e7f5f2" d="M272 97 L268 108 Q269 122 281 123 H305 Q317 123 326 97 M294 97 Q286 104 293 115 M346 97 H382 V155 H345 Z M342 155 H385 V161 H342 Z"/>
    <path stroke="#72d0d3" d="M352 102 V151 M376 102 V151 M198 57 V51 H218 V57 M205 51 V43 H211 V51 M303 58 H339 M320 58 V49 H314 V44 H334 V49 H328 V58"/>
    <path stroke="#e37275" d="M243 81 H252 L254 84 L246 88 M259 80 H269 L271 83 L265 87 M365 79 H378"/>
    <path stroke="#83cb93" d="M171 115 L187 110 M353 93 H377 M449 92 H469"/>
    <path stroke="#ebcb81" d="M77 143 L92 139 L96 142 L81 147 Z M206 45 H210 M570 53 H576"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="69" y="105" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="344" y="104" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="225" y="24" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="550" y="56" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="468" y="74" width="43.33" height="26.67"/>
  </g>
</svg>
'''


def main():
    """Regenerate this gun only, including its workshop and PM handoff files."""
    from pathlib import Path
    from runpy import run_path

    tools = Path(__file__).resolve().parents[1]
    generator = run_path(str(tools / "armory_assets.py"))
    spec = generator["GunSpec"]("thompson_m1928", build=build, **SPEC)
    geometry = generator["Geometry"](generator["BASE_TILES"])
    generator["write_body"](spec, geometry)
    generator["sprite"](spec.name + "_blank", spec.blank_mark)

    workshop = generator["ASSETS"] / "workshop" / f"{spec.name}.svg"
    with workshop.open("w", encoding="utf-8", newline="\n") as drawing:
        drawing.write(workshop_svg())
    key = f"item.beatjapgun.{spec.name}"
    generator["put"](tools.parents[1] / "_lang_fragment.json", {
        "zh_cn": {key: "汤姆逊冲锋枪（M1928）", key + "_blank": "汤姆逊（M1928）枪身毛坯"},
        "en_us": {key: "Thompson M1928 SMG", key + "_blank": "Thompson M1928 Body Blank"},
    })


if __name__ == "__main__":
    main()
