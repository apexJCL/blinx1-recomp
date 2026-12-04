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
    if (argv[1][0] == 'w') {
        /* "w k p end type:x:z ...": wide_shutter_stretch over records as
         * below; prints the return, then each record's x and z bits */
        static unsigned char mem[1 << 20];
        float k = strtof(argv[2], NULL);
        unsigned p = (unsigned)strtoul(argv[3], NULL, 16);
        unsigned end = (unsigned)strtoul(argv[4], NULL, 16);
        int n = argc - 5;
        for (int i = 0; i < n; i++) {
            unsigned type, x, z;
            sscanf(argv[5 + i], "%x:%x:%x", &type, &x, &z);
            memcpy(mem + 0x100 + 0x34 * i, &type, 4);
            memcpy(mem + 0x100 + 0x34 * i + 0x10, &x, 4);
            memcpy(mem + 0x100 + 0x34 * i + 0x18, &z, 4);
        }
        printf("%d\n", wide_shutter_stretch(mem, p, end, k));
        for (int i = 0; i < n; i++) {
            unsigned x, z;
            memcpy(&x, mem + 0x100 + 0x34 * i + 0x10, 4);
            memcpy(&z, mem + 0x100 + 0x34 * i + 0x18, 4);
            printf("%08X %08X\n", x, z);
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
    assert "name:gfx_shutter" in mods["hook_functions"]
    manual = _read("src", "recomp_manual.c")
    for n in ("gfx_sphere_visible", "gfx_lens_flare", "gfx_shutter"):
        # a function has one owner: a wrap here would be a second sub_X
        assert not re.search(rf"XBR_(FN|GEN)\({n}\)", manual), n
        assert re.search(rf'name = "{n}"\nkind = "function"', _read("config", "names.toml"))
    mod = _read("src", "wide_mod.c")
    assert "api->hook(XBR_VA(gfx_sphere_visible), pre_cull, post_cull, 0, NULL)" in mod
    assert "api->hook(XBR_VA(gfx_lens_flare), pre_flare, post_flare, 0, NULL)" in mod
    assert "api->hook(XBR_VA(gfx_shutter), pre_frame, post_frame, 0, NULL)" in mod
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
    for k in ("wide.cull", "wide.flare", "wide.frame"):
        assert f'mods."{k}"' in doc, k


def test_config_default():
    cfg = _read("packaging", "config.default.toml")
    for k in ("cull", "flare", "frame"):
        assert f'# "wide.{k}" = "on"' in cfg, k
    # The switch follows [display] aspect: no key to show.
    assert '"wide.enable" =' not in cfg
    assert "switch follows [display] aspect" in cfg


def test_defaults_on():
    # The shipped behaviour before the tracker item: cull and flare were always on.
    # The frame does nothing at 4:3 either, so it is on too.
    src = _read("src", "wide_mod.c")
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    rows = re.findall(r"XBOX_SET_ENUM, ENHANCE_LIVE, ([\w |]+), (\d+),", table)
    assert rows == [
        ("XBOX_SET_ENABLE | WIDE_FOLLOWS", "1"),
        ("0", "1"),
        ("0", "1"),
        ("0", "1"),
    ]


def test_switch_follows_the_aspect():
    # the tracker item: the switch is the toolkit's follows-aspect one where the
    # toolkit has it (on wider than 4:3, off at 4:3, read-only), and an
    # ordinary switch on an older toolkit, so the game still builds.
    src = _read("src", "wide_mod.c")
    assert re.search(
        r"#ifdef XBOX_SET_FOLLOWS_ASPECT\n#  define WIDE_FOLLOWS XBOX_SET_FOLLOWS_ASPECT\n"
        r"#else\n#  define WIDE_FOLLOWS 0\n#endif",
        src,
    )
    assert src.index("#  define WIDE_FOLLOWS") > src.index('include "mod.h"')
    doc = _read("docs", "env.md")
    assert "The switch follows `display.aspect`" in doc


def test_help_fits_the_tooltip():
    # The menu copies a row's help into 160 bytes (enhance_menu.c, struct
    # row): anything past 159 is cut.
    src = _read("src", "wide_mod.c")
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    table = re.sub(r"/\*.*?\*/", "", table, flags=re.S)
    texts = ["".join(re.findall(r'"([^"]*)"', m)) for m in re.findall(r'(?:"[^"]*"\s*)+', table)]
    helps = [t for t in texts if t.endswith(".")]
    assert len(helps) == 4
    for t in helps:
        assert len(t.encode()) <= 159, (t, len(t.encode()))


HALF = _b(0.5)


def _stretch(k, recs, p="100", end=None):
    end = end or "%x" % (0x100 + 0x34 * len(recs))
    out = _run("w", repr(k), p, end, *[f"{t:x}:{x:x}:{z:x}" for t, x, z in recs])
    return int(out[0]), [(int(a, 16), int(b, 16)) for a, b in zip(out[1::2], out[2::2])]


@needs_cc
def test_frame_stretch_scales_vertex_x_and_moves_z_off_both_layers():
    k = 16 / 9 / (4 / 3)
    recs = [
        (1, _b(5.0), ONE),  # header: untouched
        (2, _b(-320.0), HALF),  # the fade quad's corner at w 0.5 (a 1/n layer)
        (2, _b(320.0), ONE),  # a piece at w 1 (the whole-w layer)
        (2, _b(0.0), 0),  # +0.0 z: x scales, z stays
        (2, _b(100.0), NEG),  # a negative z stays
        (2, INF, ONE),  # a non-finite x is not ours
        (3, _b(7.0), ONE),  # end record
    ]
    n, got = _stretch(k, recs)
    assert n == 4
    kf = _f(_b(k))
    assert got[0] == (_b(5.0), ONE)
    assert got[1] == (_b(_f(_b(-320.0 * kf))), HALF + 64)
    assert abs(_f(got[1][0]) + 320 * 4 / 3) < 1e-3
    assert got[2] == (_b(_f(_b(320.0 * kf))), ONE + 64)
    assert got[3] == (_b(0.0), 0)
    assert got[4][1] == NEG and abs(_f(got[4][0]) - 100 * k) < 1e-3
    assert got[5] == (INF, ONE)
    assert got[6] == (_b(7.0), ONE)
    # 64 ulps clear the toolkit's 1/n test (|w n - 1| <= 1e-6) at 0.5
    assert abs(_f(HALF + 64) * 2 - 1) > 1e-6


@needs_cc
def test_frame_stretch_leaves_a_bad_run_or_factor():
    recs = [(2, _b(10.0), ONE)]
    assert _stretch(4 / 3, recs, p="200", end="100")[0] == -1
    assert _stretch(4 / 3, recs, end="%x" % (0x100 + 0x34 * 4097))[0] == -1
    for k in (1.0, 0.5, float("inf"), float("nan")):
        n, got = _stretch(k, recs)
        assert n == -1 and got == [(_b(10.0), ONE)], k


def test_main_registers_the_mod():
    src = _read("src", "main.c")
    assert "wide_mod()" in src
    n = int(re.search(r"mods\[(\d+)\];", src).group(1))
    assert n > src.count("_mod()) != NULL")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
