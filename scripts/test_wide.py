#!/usr/bin/env python3
"""Tests for the wide mod (src/wide_fix.c, src/wide_mod.c; openspec change
wide-mod).

Compiles a small driver against wide_fix.c and checks the cull factor (0 at
4:3 and narrower, (4/3)/A when wider) and the flare nudge on a fake 2D
queue (vertex records with a positive finite z move one ulp, nothing else
does, an implausible run is left alone). Also checks that the two functions
are hook slots by name and no longer wrapped in recomp_manual.c, that the
env row, docs/env.md and config.default.toml agree, that each help fits the
menu's tooltip, and that main.c registers the mod.

  python3 scripts/test_wide.py
  uv run pytest scripts/test_wide.py

The C tests skip when no C compiler is on PATH.
"""

import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

import pytest
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "src")

DRIVER = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "wide_fix.h"
int main(int argc, char **argv)
{
    if (argv[1][0] == 's') {
        /* pairs aw ah: the factor's bits */
        for (int i = 2; i + 1 < argc; i += 2) {
            float s = wide_cull_scale((unsigned)atoi(argv[i]), (unsigned)atoi(argv[i + 1]));
            unsigned u;
            memcpy(&u, &s, 4);
            printf("%08X\n", u);
        }
        return 0;
    }
    /* "f p end type:z ...": records of 0x34 bytes from 0x100 in a 1 MB
     * fake guest memory; prints the return, then each record's z bits */
    {
        static unsigned char mem[1 << 20];
        unsigned p = (unsigned)strtoul(argv[2], NULL, 16);
        unsigned end = (unsigned)strtoul(argv[3], NULL, 16);
        int n = argc - 4;
        for (int i = 0; i < n; i++) {
            unsigned type, z;
            sscanf(argv[4 + i], "%x:%x", &type, &z);
            memcpy(mem + 0x100 + 0x34 * i, &type, 4);
            memcpy(mem + 0x100 + 0x34 * i + 0x18, &z, 4);
        }
        printf("%d\n", wide_flare_nudge(mem, p, end));
        for (int i = 0; i < n; i++) {
            unsigned z;
            memcpy(&z, mem + 0x100 + 0x34 * i + 0x18, 4);
            printf("%08X\n", z);
        }
    }
    return 0;
}
"""


def _cc():
    return shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")


def _b(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def _f(u):
    return struct.unpack("<f", struct.pack("<I", u))[0]


def _run(*args):
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "t.c"), os.path.join(d, "t")
        with open(c, "w") as f:
            f.write(DRIVER)
        subprocess.run(
            [_cc(), "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", SRC, "-o", exe, c]
            + [os.path.join(SRC, "wide_fix.c")],
            check=True,
        )
        out = subprocess.run([exe, *args], check=True, capture_output=True, text=True)
    return out.stdout.split()


needs_cc = pytest.mark.skipif(_cc() is None, reason="no C compiler")


@needs_cc
def test_cull_scale():
    rows = _run("s", "4", "3", "5", "4", "0", "0", "16", "0", "16", "9", "16", "10", "21", "9")
    got = [_f(int(x, 16)) for x in rows]
    assert got[:4] == [0.0] * 4  # 4:3, narrower, unset: stock
    assert got[4:] == [
        _f(_b(4 * 9 / (3 * 16))),
        _f(_b(4 * 10 / (3 * 16))),
        _f(_b(4 * 9 / (3 * 21))),
    ]


ONE, NEG, INF, NAN = _b(1.0), _b(-1.0), _b(float("inf")), 0x7FC00000


@needs_cc
def test_flare_nudge_moves_vertex_z_only():
    recs = [(1, ONE), (2, ONE), (2, 0), (2, NEG), (2, INF), (2, NAN), (3, ONE), (2, 0x7F7FFFFF)]
    args = [f"{t:x}:{z:x}" for t, z in recs]
    out = _run("f", "100", "%x" % (0x100 + 0x34 * len(recs)), *args)
    assert out[0] == "2"
    zs = [int(x, 16) for x in out[1:]]
    # the vertex at 1.0 and the largest finite z move one ulp; the header,
    # the end, +0.0, a negative z and inf/nan stay
    assert zs == [ONE, ONE + 1, 0, NEG, INF, NAN, ONE, 0x7F800000]


@needs_cc
def test_flare_nudge_leaves_an_implausible_run():
    args = ["2:%x" % ONE]
    assert _run("f", "200", "100", *args) == ["-1", "%08X" % ONE]  # went back
    big = "%x" % (0x100 + 0x34 * 4097)
    assert _run("f", "100", big, *args) == ["-1", "%08X" % ONE]  # jumped
    # an empty run is fine and moves nothing
    assert _run("f", "100", "100", *args) == ["0", "%08X" % ONE]


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def test_hook_slots_by_name_and_no_wrapper():
    with open(os.path.join(ROOT, "game.toml"), "rb") as f:
        mods = tomllib.load(f)["mods"]
    assert mods["hook_functions"][:2] == ["name:gfx_sphere_visible", "name:gfx_lens_flare"]
    manual = _read("src", "recomp_manual.c")
    for n in ("gfx_sphere_visible", "gfx_lens_flare"):
        # a function has one owner: a wrap here would be a second sub_X
        assert not re.search(rf"XBR_(FN|GEN)\({n}\)", manual), n
        assert re.search(rf'name = "{n}"\nkind = "function"', _read("config", "names.toml"))
    mod = _read("src", "wide_mod.c")
    assert "api->hook(XBR_VA(gfx_sphere_visible), pre_cull, post_cull, 0, NULL)" in mod
    assert "api->hook(XBR_VA(gfx_lens_flare), pre_flare, post_flare, 0, NULL)" in mod
    # name: slots resolve per release into analysis/hooks/, so a PAL
    # analyze leaves the clone clean: no tracked copy in config/
    assert not os.path.exists(os.path.join(ROOT, "config", "hook_functions.json"))


def test_env_row_and_docs():
    env = _read("src", "env", "recomp_env_game.h")
    doc = _read("docs", "env.md")
    mod = _read("src", "wide_mod.c").split("\n")
    var, key = "RECOMP_WIDE_FIX", "mods.wide.enable"
    assert re.search(rf'X\(\w+,\s+CONFIG, "{var}",\s+NULL, "enhancements: {key},', env)
    m = re.search(rf'^\| `{var}` \| `mods."wide.enable"`:.*`src/wide_mod\.c:(\d+)` \|$', doc, re.M)
    assert m
    assert f'"{var}"' in mod[int(m.group(1)) - 1], m.group(1)
    for k in ("wide.cull", "wide.flare"):
        assert f'mods."{k}"' in doc, k


def test_config_default():
    cfg = _read("packaging", "config.default.toml")
    for k in ("enable", "cull", "flare"):
        assert f'# "wide.{k}" = "on"' in cfg, k


def test_defaults_on():
    # The shipped behaviour before the tracker item: both parts were always on.
    src = _read("src", "wide_mod.c")
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    rows = re.findall(r"XBOX_SET_ENUM, ENHANCE_LIVE, (\w+), (\d+),", table)
    assert rows == [("XBOX_SET_ENABLE", "1"), ("0", "1"), ("0", "1")]


def test_help_fits_the_tooltip():
    # The menu copies a row's help into 160 bytes (enhance_menu.c, struct
    # row): anything past 159 is cut.
    src = _read("src", "wide_mod.c")
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    table = re.sub(r"/\*.*?\*/", "", table, flags=re.S)
    texts = ["".join(re.findall(r'"([^"]*)"', m)) for m in re.findall(r'(?:"[^"]*"\s*)+', table)]
    helps = [t for t in texts if t.endswith(".")]
    assert len(helps) == 3
    for t in helps:
        assert len(t.encode()) <= 159, (t, len(t.encode()))


def test_main_registers_the_mod():
    src = _read("src", "main.c")
    assert "wide_mod()" in src
    n = int(re.search(r"mods\[(\d+)\];", src).group(1))
    assert n > src.count("_mod()) != NULL")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
