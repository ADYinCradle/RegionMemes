"""Communist forces. Add one SKINS entry per unit."""

# 八路, printed from the front around the outside of the left sleeve.
BALU_PATCH = (
    "..#..###.#..",
    ".#...#.#.###",
    ".#.#.###..#.",
    "#..#..#..###",
    ".....##..#.#",
    ".....#.#.###",
)

SKINS = {
    "balu_soldier": dict(cloth="797d79", trousers="666c68", skin="bd9274", cap="7d827e", puttees="8a897d", shoes="423f38", pockets=2, belt="leather", armband=BALU_PATCH),
    "balu_captain": dict(cloth="6f7472", trousers="626865", skin="b28769", cap="747974", puttees="818176", shoes="403b34", pockets=4, belt="wide", armband=BALU_PATCH, holster=True, binoculars=True),
}

# N / 4 / A across the front, outside and back of the left sleeve.
N4A_PATCH = (
    "............",
    "#..#" "#.#." ".##.",
    "##.#" "#.#." "#..#",
    "#.##" "###." "####",
    "#..#" "..#." "#..#",
    "............",
)
MEDIC_PATCH = (
    "............",
    ".#...#...#..",
    "###.###.###.",
    ".#...#...#..",
    ".#...#...#..",
    "............",
)

SKINS.update({
    "balu_squad_leader": dict(cloth="797b70", trousers="6e7065", skin="b98c69", cap="7b7d73", puttees="8b8877", shoes="423e36", belt="wide", armband=BALU_PATCH, kit="belt_pouches"),
    "balu_platoon_leader": dict(cloth="767975", trousers="77776b", skin="c29878", cap="777c78", puttees="8d8a79", shoes="494239", pockets=4, belt="leather", armband=BALU_PATCH, holster=True),
    "balu_regiment_commander": dict(cloth="666b64", trousers="85806d", skin="b68a6d", cap="6f746a", shoes="5d4736", pockets=4, belt="wide", armband=BALU_PATCH, holster=True, breeches=True, legwear="leather_puttees", kit="map_case"),
    "balu_division_commander": dict(cloth="606967", trousers="666f6a", skin="bb9074", cap="6b716d", shoes="383736", pockets=4, belt="sam_browne", armband=BALU_PATCH, holster=True, binoculars=True, breeches=True, legwear="riding_boots"),
    "balu_army_commander": dict(cloth="525a59", trousers="666761", skin="b78b70", cap="616966", shoes="3d3530", pockets=4, belt=None, armband=BALU_PATCH, jacket="wool_overcoat", legwear="riding_boots"),
    "n4a_soldier": dict(cloth="677786", trousers="566575", skin="c19472", cap="b39863", puttees="81878a", shoes="423d36", armband=N4A_PATCH, headwear="straw_hat"),
    "n4a_captain": dict(cloth="586d7d", trousers="4f606e", skin="b98e70", cap="657a89", puttees="727c7d", shoes="433b34", pockets=4, belt="wide", armband=N4A_PATCH, holster=True, binoculars=True),
    "nekou_soldier": dict(cloth="6e594b", trousers="51534c", skin="b48b71", cap="73604b", puttees="676557", shoes="3e3830", belt="leather", headwear="fur_cap", jacket="quilted"),
    "guerrilla": dict(cloth="5d6771", trousers="585d62", skin="b88b66", cap="d7d1bc", shoes="464238", belt=None, headwear="towel", jacket="civilian", kit="bandolier"),
    "armed_work_team": dict(cloth="36393e", trousers="3f4145", skin="c09070", hair="272320", shoes="35322e", belt="wide", jacket="civilian", kit="twin_holsters"),
    "militia": dict(cloth="8b795f", trousers="656352", skin="af825e", shoes="514638", belt=None, jacket="civilian", kit="rifle_sling"),
    "children_corps": dict(cloth="866f5c", trousers="59616a", skin="c99873", hair="352b26", shoes="494844", belt=None, jacket="civilian", legwear="shorts", kit="red_scarf"),
    "medic": dict(cloth="7d827b", trousers="6c7066", skin="c09473", cap="7b8078", puttees="8b897a", shoes="44413a", belt=None, armband=MEDIC_PATCH, armband_ink="a63a3b", kit="medical_bag"),
    "messenger": dict(cloth="6e7767", trousers="646e5f", skin="bb8c69", cap="78816f", puttees="939078", shoes="4a4339", kit="dispatch_bag"),
    "cook_squad_leader": dict(cloth="767267", trousers="5c605a", skin="bc8a68", cap="7d7b6c", puttees="7d7a6d", shoes="403b34", belt=None, kit="apron_and_pot"),
})


def save_preview():
    """Assemble the gong contact sheet from the generated 64×64 PNGs."""
    import runpy
    from pathlib import Path

    from PIL import Image, ImageDraw, ImageFont

    generator = runpy.run_path(str(Path(__file__).resolve().parents[1] / "skin_assets.py"))
    junior = ("balu_soldier", "balu_squad_leader", "balu_platoon_leader", "balu_captain")
    units = [*junior, *(unit for unit in SKINS if unit not in junior)]
    columns, width, height, gap, header = 5, 218, 242, 10, 70
    rows = (len(units) + columns - 1) // columns
    sheet = Image.new("RGB", (gap + columns * (width + gap), header + rows * (height + gap)), "#e5e0d5")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=24)
    name_font = ImageFont.load_default(size=13)
    caption = ImageFont.load_default(size=11)
    draw.text((gap + 2, 11), "Beatjap / Gong", fill="#252c2a", font=title)
    draw.text((gap + 2, 44), "Front and back at 6x  /  64 x 64 textures", fill="#4b5550", font=name_font)

    for index, unit in enumerate(units):
        x = gap + index % columns * (width + gap)
        y = header + index // columns * (height + gap)
        draw.rectangle((x, y, x + width - 1, y + height - 1), fill="#f2efe6")
        draw.text((x + 9, y + 7), unit.replace("_", " ").upper(), fill="#272e2c", font=name_font)
        with Image.open(generator["OUTPUT"] / "gong" / f"{unit}.png") as image:
            for dx, side in ((9, "front"), (113, "back")):
                draw.rectangle((x + dx, y + 24, x + dx + 95, y + 218), fill="#cecec3")
                view = generator["render_flat"](image, side).resize((16 * 6, 32 * 6), Image.Resampling.NEAREST)
                sheet.paste(view, (x + dx, y + 25), view)
                draw.text((x + dx + 48, y + 230), side.upper(), fill="#4b5550", font=caption, anchor="mm")

    generator["save_png"](sheet, generator["PREVIEW"].with_name("skins_gong.png"))


if __name__ == "__main__":
    save_preview()
