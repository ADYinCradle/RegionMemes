"""Write 26.3 gzip structure NBT with a sparse block map and indexed palette."""

from dataclasses import dataclass
import gzip
from pathlib import Path
import struct


@dataclass(frozen=True)
class NbtList:
    """Use int, float, str, NbtList or dict as the element type, even for an empty list."""

    element: type
    values: tuple


TAG_IDS = {int: 3, float: 6, str: 8, NbtList: 9, dict: 10}
DATA_VERSION = 5023


def _string(value):
    # NBT strings use Java's modified UTF-8, including surrogate pairs.
    utf16 = value.encode("utf-16-be", errors="surrogatepass")
    encoded = utf16.decode("utf-16-be", errors="surrogatepass")
    if any(ord(ch) > 0xFFFF for ch in encoded):
        encoded = "".join(chr(unit) for unit, in struct.iter_unpack(">H", utf16))
    data = encoded.encode("utf-8", errors="surrogatepass").replace(b"\x00", b"\xc0\x80")
    return struct.pack(">H", len(data)) + data


def _write_payload(out, value):
    if isinstance(value, int):
        out.write(struct.pack(">i", value))
    elif isinstance(value, float):
        out.write(struct.pack(">d", value))
    elif isinstance(value, str):
        out.write(_string(value))
    elif isinstance(value, NbtList):
        out.write(struct.pack(">Bi", TAG_IDS[value.element], len(value.values)))
        for item in value.values:
            if type(item) is not value.element:
                raise TypeError(f"Expected {value.element.__name__} in NBT list")
            _write_payload(out, item)
    elif isinstance(value, dict):
        for key, item in value.items():
            out.write(bytes((TAG_IDS[type(item)],)))
            out.write(_string(key))
            _write_payload(out, item)
        out.write(b"\x00")
    else:
        raise TypeError(type(value))


def write_nbt(path: Path, root: dict):
    """Write a named-root compound (empty name) with a reproducible gzip header."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream, gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as out:
        out.write(b"\x0a\x00\x00")
        _write_payload(out, root)


class Template:
    """Place blocks by local (x, y, z) coordinates. Unset positions preserve terrain."""

    def __init__(self, size: tuple[int, int, int]):
        self.size = size
        self._blocks = {}
        self._entities = []

    def block(self, pos, block_id, *, properties=None, nbt=None):
        """Set or replace a block, optionally with block state properties and entity NBT."""
        if len(pos) != 3 or not all(0 <= coord < length for coord, length in zip(pos, self.size)):
            raise ValueError(f"Position {pos} is outside {self.size}")
        state = (block_id, tuple(sorted((properties or {}).items())))
        self._blocks[pos] = (state, nbt)

    def jigsaw(self, pos, orientation, *, name, target="minecraft:empty", pool="minecraft:empty",
               final_state="minecraft:air", joint="aligned"):
        """Set a jigsaw connector. A receiving-only connector can omit target and pool."""
        self.block(pos, "minecraft:jigsaw", properties={"orientation": orientation}, nbt={
            "id": "minecraft:jigsaw", "name": name, "target": target, "pool": pool,
            "final_state": final_state, "joint": joint,
        })

    def entity(self, block_pos, nbt):
        """Place an entity at the horizontal center of its local block."""
        x, y, z = block_pos
        self._entities.append({
            "blockPos": NbtList(int, block_pos),
            "pos": NbtList(float, (x + 0.5, float(y), z + 0.5)),
            "nbt": nbt,
        })

    def write(self, path: Path):
        """Build the palette from the final blocks and save the template."""
        palette = []
        indices = {}
        blocks = []
        # Place blocks with entity data after the ordinary blocks, as vanilla does.
        positions = sorted(self._blocks, key=lambda pos: (self._blocks[pos][1] is not None, pos[1], pos[2], pos[0]))
        for pos in positions:
            state, nbt = self._blocks[pos]
            if state not in indices:
                indices[state] = len(palette)
                block_id, properties = state
                entry = {"id": block_id}
                if properties:
                    entry["properties"] = dict(properties)
                palette.append(entry)
            block = {"pos": NbtList(int, pos), "state": indices[state]}
            if nbt is not None:
                block["nbt"] = nbt
            blocks.append(block)

        write_nbt(path, {
            "DataVersion": DATA_VERSION,
            "size": NbtList(int, self.size),
            "palette": NbtList(dict, tuple(palette)),
            "blocks": NbtList(dict, tuple(blocks)),
            "entities": NbtList(dict, tuple(self._entities)),
        })
