"""Nationalist forces. Add one SKINS entry per unit."""

# 宪兵, printed from the front around the outside of the left sleeve.
MP_PATCH = (
    "..#.." "." ".###." ".",
    "#####" "." ".#..." ".",
    ".#..." "." ".####" ".",
    ".###." "." ".#.#." ".",
    "#####" "." "#####" ".",
    ".#.#." "." ".#.#." ".",
)

SKINS = {
    "central_soldier": dict(cloth="8e8a56", trousers="7a794d", cap="485449", headwear="m35", puttees="827957", shoes="3d382d", back_gear="field_pack"),
    "central_squad_leader": dict(cloth="817b4b", trousers="706b44", cap="465147", headwear="m35", puttees="786e50", shoes="40382d", pockets=4, belt="wide", collar_1936="sergeant", back_gear="field_pack", binoculars=True),
    "central_captain": dict(cloth="90845b", trousers="756749", cap="796d48", headwear="peaked", puttees="75654d", shoes="40362e", pockets=4, belt="sam_browne", collar_1936="captain", holster=True),
    "central_colonel": dict(cloth="746b48", trousers="5f573d", cap="665942", headwear="peaked", shoes="43372b", legwear="boots", pockets=4, belt="sam_browne", collar_1936="colonel", holster=True, binoculars=True),
    "central_general": dict(cloth="777050", trousers="686043", cap="60654a", headwear="peaked", shoes="3d362c", legwear="boots", pockets=4, belt="sam_browne", collar_1936="lieutenant_general", gloves="ded7c3", outerwear="cape"),
    "sichuan_soldier": dict(cloth="83745e", trousers="6c6654", skin="b88862", cap="b59c61", headwear="straw", shoes="9b824e", legwear="sandals", patchwork=True),
    "dadao_soldier": dict(cloth="6e7880", trousers="5c656c", cap="5d645c", headwear="brodie", puttees="72777a", shoes="3f3e39", back_gear="dadao"),
    "northeast_army": dict(cloth="7f7461", trousers="5e5d54", cap="514237", headwear="fur", puttees="686458", shoes="443a31", pockets=4),
    "expedition_soldier": dict(cloth="a3956c", trousers="998763", cap="6c7351", headwear="m1", puttees="a19573", shoes="593d2e", pockets=4),
    "military_police": dict(cloth="686d56", trousers="535c4b", cap="5c6954", headwear="peaked", shoes="3f382e", legwear="boots", pockets=4, belt="wide", gloves="e5e0d3", armband=MP_PATCH),
    "juntong_agent": dict(cloth="a08664", trousers="504a44", skin="c39979", cap="51483f", headwear="fedora", shoes="383532", belt=None, outerwear="trench", sunglasses=True),
}
