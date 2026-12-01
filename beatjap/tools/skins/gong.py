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
