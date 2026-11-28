#!/usr/bin/env python3
"""The texture pack's archive hook: prints the index of one BLiNX 1 .mit
archive, for `blinx1 enhance textures` (xboxrecomp-cli docs/texture-pack.md,
hook protocol 1). The game loads each stage's, player skin's and shop's
textures from these, so without them a pack would only name the loose
media/*.dds files.

  python3 -I scripts/mit_index.py index game_files/media/rd11.mit

A .mit is a 16-byte header (magic "MIT\\0", the entry count, the offset of
the data, 0), then one 0x30-byte row per entry: the NUL-padded name in the
first 0x2c bytes and the size as a u32 at 0x2c. The files follow in row
order from the data offset, each starting on a 16-byte boundary. Every name
gets the archive's stem as its folder (rd11/x.dds), so a rule can name one
archive; patterns on the bare name still match through the `*`.

Standard library only: the CLI runs it isolated (-I) on the owner's dump.
"""

import json
import os
import struct
import sys

MAGIC = b"MIT\0"
HEAD = 0x10
ROW = 0x30
NAME = 0x2C
ALIGN = 16


class MitError(Exception):
    pass


def index(data, stem):
    """[{"name", "offset", "size"}] of a .mit's bytes, or MitError."""
    if len(data) < HEAD or data[:4] != MAGIC:
        raise MitError("not a .mit archive")
    _, n, start, _ = struct.unpack_from("<4sIII", data)
    if start != HEAD + n * ROW or start > len(data):
        raise MitError("data offset %#x does not follow %d rows" % (start, n))
    out, off = [], start
    for i in range(n):
        row = HEAD + i * ROW
        name = data[row : row + NAME].split(b"\0", 1)[0].decode("ascii", "replace")
        (size,) = struct.unpack_from("<I", data, row + NAME)
        off = (off + ALIGN - 1) // ALIGN * ALIGN
        if not name:
            raise MitError("entry %d has no name" % i)
        if off + size > len(data):
            raise MitError("entry %d (%s): %d bytes at %#x run past the end" % (i, name, size, off))
        out.append({"name": "%s/%s" % (stem, name), "offset": off, "size": size})
        off += size
    return out


def main(argv):
    if len(argv) != 3 or argv[1] != "index":
        print("usage: mit_index.py index ARCHIVE.mit", file=sys.stderr)
        return 2
    path = argv[2]
    with open(path, "rb") as f:
        data = f.read()
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    try:
        rows = index(data, stem)
    except MitError as e:
        print("%s: %s" % (path, e), file=sys.stderr)
        return 1
    json.dump({"xbr_archive_index": 1, "entries": rows}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
