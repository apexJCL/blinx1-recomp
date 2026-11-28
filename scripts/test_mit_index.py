#!/usr/bin/env python3
"""Tests for mit_index.py, the texture pack's .mit hook: the index it
prints for a built archive, the 16-byte alignment between files, and the
archives it refuses. Built archives only, so it runs without game files.

  python3 scripts/test_mit_index.py
  python3 -m pytest scripts/test_mit_index.py

Exit 0 when every test passes. Standard library only.
"""

import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mit_index  # noqa: E402


def mit(files):
    """A .mit of [(name, bytes)], laid out as the game's are."""
    n = len(files)
    start = 0x10 + n * 0x30
    rows = b"".join(struct.pack("<44sI", name.encode(), len(b)) for name, b in files)
    body = b""
    for _, b in files:
        body += b"\0" * (-(start + len(body)) % 16) + b
    return struct.pack("<4sIII", b"MIT\0", n, start, 0) + rows + body


def test_rows_point_at_each_file():
    files = [("a_kao00.dds", b"DDS " + b"x" * 13), ("h_gamen_stop.dds", b"DDS " + b"y" * 40)]
    data = mit(files)
    rows = mit_index.index(data, "rd11")
    assert [r["name"] for r in rows] == ["rd11/a_kao00.dds", "rd11/h_gamen_stop.dds"]
    for r, (_, b) in zip(rows, files):
        assert data[r["offset"] : r["offset"] + r["size"]] == b
        assert r["offset"] % 16 == 0


def test_bad_archives_are_refused():
    good = mit([("a.dds", b"DDS 1234")])
    bad_cases = (
        b"XIT\0" + good[4:],
        good[:8] + struct.pack("<I", 0x20) + good[12:],
        good[:4] + struct.pack("<I", 2) + good[8:],  # 2 rows, but data at 1 row's end
        mit([("", b"DDS 1234")]),
        good[:-2],
    )
    for bad in bad_cases:
        try:
            mit_index.index(bad, "x")
        except mit_index.MitError:
            continue
        raise AssertionError("accepted a bad archive")


def test_prints_protocol_1():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "Shop01_US.mit")
        with open(path, "wb") as f:
            f.write(mit([("i_s_item.dds", b"DDS abc")]))
        p = subprocess.run(
            [sys.executable, "-I", os.path.join(HERE, "mit_index.py"), "index", path],
            capture_output=True,
            check=True,
        )
    doc = json.loads(p.stdout)
    assert doc["xbr_archive_index"] == 1
    assert doc["entries"] == [{"name": "shop01_us/i_s_item.dds", "offset": 0x40, "size": 7}]


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                fails += 1
                print("FAIL", name, e)
    sys.exit(1 if fails else 0)
