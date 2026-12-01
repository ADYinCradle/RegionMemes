"""Japanese Taisho Type 11 light machine gun, exterior game model."""

from pathlib import Path
from runpy import run_path

SPEC = {"gui_scale": .48, "registered": False, "blank_mark": 5}

# Australian War Memorial RELAWM31060, using the Zhongzheng / Type 38 scale.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -9.8
BUTT = round(MUZZLE + 1104 * UNITS_PER_MM, 3)


def bipod(g):
    parts = []
    for side in (-1, 1):
        x = 8 + side * .82
        hinge = {"origin": [x, 8.19, -5.80], "axis": "z", "angle": side * 22.5}
        parts.extend([
            g.box([x - .24, 1.92, -6.06], [x + .24, 8.24, -5.52], "blued", hinge),
            g.box([x - .27, 3.88, -6.09], [x + .27, 7.40, -5.47], "steel", hinge),
            g.box([x - .39, 1.80, -6.43], [x + .39, 2.24, -5.16], "black", hinge),
        ])
    return parts


SPEC["bipod"] = bipod


def build(g):
    body = [
        # Narrow muzzle, ribbed barrel and the tube below it.
        *g.rounded_strip(MUZZLE, 3.03, 9.79, 10.64, .86, "blued"),
        g.strip(-9.28, -8.62, 10.55, 10.82, .85, "steel", 8.32),
        g.strip(-9.08, -8.81, 10.78, 11.20, .32, "blued", 8.50),
        *g.rounded_strip(-8.14, 3.34, 8.44, 9.35, .91, "black"),
        g.strip(-8.21, -7.49, 8.22, 9.62, 1.28, "steel"),
        *g.rounded_strip(-6.18, -5.39, 8.15, 11.09, 1.72, "blued"),
        # Receiver, right-side sight and offset left hopper.
        g.strip(2.17, 11.30, 8.15, 10.91, 2.33, "blued"),
        g.strip(2.50, 10.41, 10.88, 11.18, 1.92, "steel"),
        g.strip(2.70, 11.34, 8.00, 8.39, 2.07, "black"),
        g.strip(3.12, 6.14, 11.13, 11.53, .65, "blued", 8.50),
        g.strip(5.53, 6.17, 11.51, 11.85, .78, "steel", 8.50),
        g.strip(4.65, 8.92, 9.36, 10.12, .26, "inset", 9.19),
        g.strip(7.40, 8.16, 9.57, 9.95, .71, "steel", 9.39),
        g.strip(7.33, 8.22, 9.35, 10.15, .38, "black", 9.79),
        g.box([5.98, 8.28, 3.05], [7.11, 9.16, 7.53], "black"),
        g.box([5.43, 9.05, 2.72], [7.06, 9.81, 7.83], "blued"),
        g.box([4.89, 9.74, 2.55], [7.03, 10.63, 8.11], "blued"),
        g.box([4.34, 10.57, 2.40], [7.13, 11.42, 8.30], "steel"),
        g.box([4.24, 11.40, 2.31], [7.02, 11.62, 8.39], "blued"),
        g.box([4.44, 11.59, 2.67], [6.81, 11.73, 8.12], "inset"),
        g.strip(2.73, 8.10, 11.55, 11.84, .27, "steel", 6.60),
        g.strip(5.61, 7.54, 8.01, 8.43, .64, "inset", 6.41),
        *g.guard(8.29, 6.75, 2.78),
        g.tilted_strip(9.53, 9.83, 7.02, 8.14, .28, "steel",
                       [8, 8.10, 9.69], 22.5),
        # The wrist slopes down while the stock's center moves to the right.
        g.strip(10.89, 12.21, 7.77, 9.91, 2.04, "black", 8.17),
        g.tilted_strip(11.78, 15.73, 7.65, 9.54, 1.67, "walnut",
                       [8.41, 8.65, 11.78], 22.5, 8.41),
    ]
    for front, back, x, bottom, top, width in (
        (13.54, 15.34, 8.62, 6.56, 8.38, 1.79),
        (15.28, 17.45, 8.89, 5.72, 8.08, 2.04),
        (17.36, 19.33, 9.15, 4.97, 7.92, 2.26),
        (19.25, BUTT - .22, 9.39, 4.48, 7.80, 2.46),
    ):
        body.extend([
            g.strip(front, back, bottom + .21, top - .18, width, "walnut", x),
            g.strip(front, back, bottom, top, width * .78, "walnut", x),
        ])
    body.extend([
        g.strip(BUTT - .23, BUTT, 4.44, 7.83, 2.32, "blued", 9.39),
        g.strip(BUTT - .24, BUTT - .04, 4.58, 7.68, 2.49, "black", 9.39),
    ])

    for first, count, diameter in ((-7.38, 4, 1.22), (-5.26, 23, 1.57)):
        for index in range(count):
            z = round(first + index * .32, 2)
            body.extend(g.rounded_strip(z, round(z + .16, 2),
                                        round(10.21 - diameter / 2, 3),
                                        round(10.21 + diameter / 2, 3),
                                        diameter, "steel"))

    # Splayed legs sit on a shared collar under the barrel.
    body.append(g.strip(-6.14, -5.49, 7.94, 8.52, 2.25, "steel"))
    body.extend(bipod(g))

    extension = [
        g.box([4.63, 11.72, 3.06], [6.69, 12.08, 7.76], "inset"),
        g.box([4.37, 12.06, 2.82], [6.94, 12.23, 7.99], "steel"),
    ]
    optic = [
        g.strip(6.41, 7.06, 11.13, 12.51, .66, "steel", 8.54),
        g.strip(8.81, 9.47, 11.13, 12.51, .66, "steel", 8.54),
        g.strip(5.57, 10.36, 12.12, 13.25, 1.12, "black", 8.54),
        g.strip(5.28, 6.14, 11.98, 13.40, 1.42, "blued", 8.54),
        g.strip(5.23, 5.30, 12.16, 13.22, 1.05, "glass", 8.54),
    ]
    return body, extension, optic


def write_workshop(path):
    """Write the hopper-side elevation and workshop fitting anchors."""
    fins = " ".join(f"M{x} 73 V91" for x in range(383, 550, 7))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 192" width="640" height="192" fill="none" stroke-width="3.3333" stroke-linecap="butt" stroke-linejoin="miter">
  <title>歪把子（大正十一年式轻机枪）· 工坊侧视</title>
  <g id="guide">
    <path stroke="#72d0d3" opacity="0.29" d="M12 170 H629 M627 49 V181"/>
  </g>
  <g id="body">
    <path stroke="#72d0d3" d="M22 108 L68 110 Q112 108 152 85 L195 77 L199 95 Q167 103 136 119 L54 146 Q33 153 22 153 Z M28 114 L29 148 M40 118 L73 119 Q111 115 144 99 M46 142 L132 118"/>
    <path stroke="#e7f5f2" d="M194 76 H206 V66 H260 M327 66 H369 L380 73 H549 L553 69 H568 V76 H586 V77 H616 V86 H585 V87 H568 V94 H548 L544 91 H380 L366 98 H208 L195 95 M205 70 V98 M262 65 H328 L320 73 H271 Z M271 73 L278 91 H309 L320 73 M282 82 H313 M279 91 H311 M258 62 H329 M307 62 V57 H324 V62"/>
    <path stroke="#e7f5f2" d="{fins} M574 77 V87 M581 77 V87 M594 77 L599 72 L601 65 H606 L608 77 M611 78 V86 M289 98 H367 L383 101 H541 M567 101 H584 V91 H569"/>
    <path stroke="#72d0d3" d="M212 98 V108 Q212 117 221 117 H244 Q256 117 259 98 M232 99 Q229 107 235 110 M539 92 H566 V109 H550 L539 102 Z M544 106 L525 163 L514 173 H533 L551 111 M556 110 L568 164 L564 175 H584 L577 166 L563 108"/>
    <path stroke="#ebcb81" d="M71 132 L90 127 L93 132 L74 138 Z M312 58 H321 M601 68 H605 M548 101 H554"/>
    <path stroke="#e37275" d="M267 67 H318 M281 91 H303 M211 78 H224 M555 76 V89"/>
    <path stroke="#83cb93" d="M96 116 L119 108 M338 93 H362 M391 96 H526 M541 129 L532 154 M565 132 L571 155"/>
  </g>
  <g id="fittings" display="none">
    <image id="buddy_portrait" href="fittings/buddy_portrait.svg" x="57" y="113" width="46.67" height="53.33"/>
    <image id="extended_magazine" href="fittings/extended_magazine.svg" x="272" y="29" width="40" height="40"/>
    <image id="scope" href="fittings/scope.svg" x="193" y="39" width="83.33" height="26.67"/>
    <image id="calibration_screw" href="fittings/calibration_screw.svg" x="558" y="72" width="46.67" height="23.33"/>
    <image id="quick_release" href="fittings/quick_release.svg" x="516" y="88" width="43.33" height="26.67"/>
  </g>
</svg>
""", encoding="utf-8", newline="\n")


def main():
    """Regenerate this gun using the existing atlas and shared writers."""
    tool = run_path(str(Path(__file__).resolve().parents[1] / "armory_assets.py"))
    specs = tool["load_specs"]()
    spec = next(spec for spec in specs if spec.name == Path(__file__).stem)
    geometry = tool["Geometry"](tool["material_tiles"](specs))
    tool["write_body"](spec, geometry)
    tool["sprite"](spec.name + "_blank", spec.blank_mark)
    write_workshop(tool["ASSETS"] / "workshop" / f"{spec.name}.svg")


if __name__ == "__main__":
    main()
