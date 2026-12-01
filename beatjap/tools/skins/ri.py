"""Japanese forces. Add one SKINS entry per unit."""

SKINS = {
    "ri_private": dict(cloth="999063", trousers="80764d", skin="ba8d6c", cap="9d9163", headgear="field", neck_flap="aa9a69", puttees="928558", shoes="534434", pockets=4, collar_rank="private", kit="rifleman"),
    "ri_sergeant": dict(cloth="897e54", trousers="786e4b", skin="b38665", cap="716744", headgear="field", puttees="7c7451", shoes="504133", pockets=4, belt="wide", collar_rank="nco", kit="sergeant"),
    "ri_lieutenant": dict(cloth="7d7e51", trousers="716b49", skin="c19675", cap="646446", headgear="field", shoes="514031", pockets=4, belt="sam_browne", collar_rank="lieutenant", tall_boots=True, binoculars=True, kit="sword"),
    "ri_colonel": dict(cloth="998457", trousers="796749", skin="b7896a", cap="87744d", headgear="service", shoes="533a2d", pockets=4, belt="sam_browne", collar_rank="colonel", tall_boots=True, kit="colonel"),
    "ri_general": dict(cloth="74734c", trousers="626144", skin="bb9073", hair="52463b", cap="5b5c40", headgear="service", shoes="3f352b", pockets=4, belt="wide", collar_rank="lieutenant_general", tall_boots=True, kit="general"),
    "ri_machine_gunner": dict(cloth="887a4f", trousers="796b49", skin="b78b66", cap="625640", headgear="helmet", puttees="81734f", shoes="493d30", pockets=4, collar_rank="private", kit="machine_gunner"),
    "ri_gas_soldier": dict(cloth="8c8668", trousers="746f52", skin="b68b6d", cap="535440", headgear="helmet", puttees="858064", shoes="4c4538", pockets=4, collar_rank="private", kit="respirator"),
    "ri_sniper": dict(cloth="686c4b", trousers="636345", skin="b38363", cap="55583c", headgear="helmet", puttees="817e54", shoes="4f4634", pockets=4, collar_rank="private", kit="foliage"),
    # 憲兵, wrapped from the front around the outside of the left sleeve.
    "ri_kempeitai": dict(cloth="827953", trousers="756a4c", skin="bd9070", cap="756949", headgear="service", puttees="898060", shoes="4d3c31", pockets=4, belt="wide", collar_rank="nco", holster=True, kit="police", armband=("..#.....###.", "#####..#....", ".#.#...###..", ".###...#.#..", ".#.#..#####.", "#.#.#..#.#.."), armband_ink="973d35"),
    "ri_tokko": dict(cloth="766b5c", trousers="514a43", skin="b78d73", cap="47433c", headgear="fedora", shoes="38332e", pockets=4, belt=None, kit="trench_coat"),
    "ri_dog_handler": dict(cloth="858258", trousers="75734c", skin="bd906b", cap="707149", headgear="field", neck_flap="959569", puttees="878855", shoes="4d4230", pockets=4, collar_rank="private", kit="dog_lead"),
    "ri_miku": dict(cloth="ab8b53", trousers="6e4536", skin="e7af8d", hair="317f70", cap="8e6e45", headgear="service", shoes="4b3531", tall_boots=True),
}
