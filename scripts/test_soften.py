#!/usr/bin/env python3
"""Tests for the soften mod (src/soften.c, src/soften_mod.c).

Compiles a small driver against soften.c and checks the tap: the game's
pair (t1.u = t0.u - 1) moves to t0.u - k, anything else is left alone, the
quad's move and restore work on a fake quad, a bilinear sample at the moved
tap gives the stated weights, and the offset is stock until configured and
fine is stock at 1x. Also checks that the env
rows, docs/env.md, config.default.toml and the names agree, that the help
fits the menu's tooltip, and that main.c registers the mod.

  python3 scripts/test_soften.py
  uv run pytest scripts/test_soften.py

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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "src")

DRIVER = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "soften.h"
int main(int argc, char **argv)
{
    /* first: "state", or triples t0 t1 (float bits, hex) k */
    if (argc > 1 && argv[1][0] == 's') {
        /* offset at scales 1, 2 and 3 */
#define ROW() printf("%.17g %.17g %.17g\n", soften_offset(1), soften_offset(2), soften_offset(3))
        ROW();
        soften_configure(SOFTEN_ON, 1.0);
        ROW();
        soften_configure(SOFTEN_FINE, 1.0);
        ROW();
        soften_configure(SOFTEN_FINE, 0.5);
        ROW();
        soften_configure(SOFTEN_ON, 0.5);
        ROW();
        soften_configure(SOFTEN_OFF, 1.0);
        ROW();
        soften_configure(7, 1.0);   /* unknown: the game's */
        ROW();
        return 0;
    }
    if (argc > 1 && argv[1][0] == 'q') {
        /* A fake focus_base_quad: stride 0x24, t0.u at +0x14, t1.u at
         * +0x1C, the game's u values. Prints one line per check: moved,
         * then the four t1.u values. */
        static const float t0[4] = { 0.0f, 640.0f, 640.0f, 0.0f };
        uint8_t q[4 * 0x24], keep[sizeof q];
        uint32_t orig[4], ours[4];
        float f;
        int m;

        for (unsigned i = 0; i < sizeof q; i++)
            q[i] = (uint8_t)(i * 7u);
        for (int i = 0; i < 4; i++) {
            memcpy(q + i * 0x24 + 0x14, &t0[i], 4);
            f = t0[i] - 1.0f;
            memcpy(q + i * 0x24 + 0x1C, &f, 4);
        }
        memcpy(keep, q, sizeof q);
#define T1(i) (memcpy(&f, q + (i) * 0x24 + 0x1C, 4), (double)f)
#define LINE(m) printf("%d %.9g %.9g %.9g %.9g %d\n", (m), T1(0), T1(1), T1(2), T1(3), \
                       memcmp(q, keep, sizeof q) == 0)
        /* d 1: nothing written */
        m = soften_quad_move(q, 0x24, 0x14, 0x1C, 1.0, orig, ours);
        LINE(m);
        /* d 0.25: moved, then back byte for byte */
        m = soften_quad_move(q, 0x24, 0x14, 0x1C, 0.25, orig, ours);
        LINE(m);
        soften_quad_restore(q, 0x24, 0x1C, orig, ours);
        LINE(0);
        /* vertex 2 not the game's layout: left alone */
        f = 640.0f;
        memcpy(q + 2 * 0x24 + 0x1C, &f, 4);
        memcpy(keep, q, sizeof q);
        m = soften_quad_move(q, 0x24, 0x14, 0x1C, 0.0, orig, ours);
        LINE(m);
        /* vertex 1 rewritten by another thread before the restore: kept */
        f = 123.0f;
        memcpy(q + 1 * 0x24 + 0x1C, &f, 4);
        soften_quad_restore(q, 0x24, 0x1C, orig, ours);
        LINE(0);
        return 0;
    }
    for (int i = 1; i + 2 < argc; i += 3) {
        uint32_t out = 0xDEADBEEFu;
        int r = soften_tap((uint32_t)strtoul(argv[i], NULL, 16),
                           (uint32_t)strtoul(argv[i + 1], NULL, 16),
                           strtod(argv[i + 2], NULL), &out);
        printf("%d %08X\n", r, (unsigned)out);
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
            + [os.path.join(SRC, "soften.c"), "-lm"],
            check=True,
        )
        out = subprocess.run([exe, *args], check=True, capture_output=True, text=True)
    return [line.split() for line in out.stdout.split("\n")[:-1]]


def _tap(*triples):
    """[(moved, t1)] for each (t0, t1, k), floats through the C tap."""
    args = []
    for t0, t1, k in triples:
        args += [f"{_b(t0):08X}", f"{_b(t1):08X}", repr(k)]
    return [(int(r), _f(int(u, 16))) for r, u in _run(*args)]


needs_cc = pytest.mark.skipif(_cc() is None, reason="no C compiler")


@needs_cc
def test_game_quad_moves():
    # The quad's four t0.u/t1.u pairs (focus_base_quad, NTSC 0x1ECA20).
    rows = _tap((0.0, -1.0, 0.0), (0.0, -1.0, 0.5), (640.0, 639.0, 0.25), (640.0, 639.0, 1.0))
    assert rows == [(1, 0.0), (1, -0.5), (1, 639.75), (1, 639.0)]


@needs_cc
def test_strength_clamped():
    rows = _tap((640.0, 639.0, 2.0), (640.0, 639.0, -1.0), (0.0, -1.0, float("nan")))
    assert rows == [(1, 639.0), (1, 640.0), (1, 0.0)]


@needs_cc
def test_other_layouts_left_alone():
    nan, inf = float("nan"), float("inf")
    rows = _tap(
        (0.0, 0.0, 0.0), (0.0, -2.0, 0.0), (640.0, 640.0, 0.5), (nan, -1.0, 0.0), (inf, inf, 0.0)
    )
    assert [r for r, _ in rows] == [0] * 5
    # *out untouched
    assert all(_b(u) == 0xDEADBEEF for _, u in rows)


@needs_cc
def test_state():
    # Stock before configure; fine is exactly 1 (stock, nothing moved) at
    # scale 1 and k / scale above it.
    rows = [[float(x) for x in r] for r in _run("state")]
    third = 1.0 / 3.0
    assert rows == [
        [1, 1, 1],
        [1, 1, 1],
        [1, 0.5, pytest.approx(third)],
        [0.5, 0.25, pytest.approx(0.5 * third)],
        [0.5, 0.5, 0.5],
        [0, 0, 0],
        [1, 1, 1],
    ]


@needs_cc
def test_quad_move_and_restore():
    rows = [r[:5] + [r[5]] for r in _run("quad")]
    rows = [[int(r[0])] + [float(x) for x in r[1:5]] + [int(r[5])] for r in rows]
    stock = [-1.0, 639.0, 639.0, -1.0]
    assert rows[0] == [0, *stock, 1]  # d 1 writes nothing
    assert rows[1] == [1, -0.25, 639.75, 639.75, -0.25, 0]
    assert rows[2] == [0, *stock, 1]  # every byte back
    assert rows[3] == [1, 0.0, 640.0, 640.0, 0.0, 0]  # vertex 2 (640, 640) not moved
    assert rows[4] == [0, -1.0, 123.0, 640.0, -1.0, 0]  # another writer's word kept


@needs_cc
def test_weights():
    # psFocusBase: out = 0.5 * t0 + 0.5 * t1. At pixel x, t0 samples texel
    # x's centre, t1 the same point shifted by the C tap's offset; a
    # bilinear sample there over any texels F must give
    # (1 - d/2) F(x) + (d/2) F(x - 1).
    F = [3.0, 11.0, 7.0, 19.0, 2.0]

    def bilinear(u):
        i = int(u - 0.5 + 1e9) - int(1e9)
        w = (u - 0.5) - i
        return (1 - w) * F[i] + w * F[i + 1]

    for k in (1.0, 0.5, 1.0 / 3.0, 0.0):
        ((_, t1),) = _tap((640.0, 639.0, k))
        d = 640.0 - t1
        for x in range(1, len(F) - 1):
            out = 0.5 * F[x] + 0.5 * bilinear(x + 0.5 - d)
            assert out == pytest.approx((1 - d / 2) * F[x] + (d / 2) * F[x - 1])


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


ROWS = {"RECOMP_SOFTEN": "fx.soften", "RECOMP_SOFTEN_INTENSITY": "fx.soften_intensity"}


def test_env_rows_and_docs():
    env = _read("src", "env", "recomp_env_game.h")
    doc = _read("docs", "env.md")
    mod = _read("src", "soften_mod.c").split("\n")
    for var, key in ROWS.items():
        assert re.search(rf'X\(\w+,\s+CONFIG, "{var}",\s+NULL, "enhancements: {key},', env), var
        m = re.search(rf"^\| `{var}` \| `{key}`:.*`src/soften_mod\.c:(\d+)` \|$", doc, re.M)
        assert m, var
        assert f'"{var}"' in mod[int(m.group(1)) - 1], (var, m.group(1))
        assert f'"{key}"' in _read("src", "soften_mod.c")


def test_config_default():
    cfg = _read("packaging", "config.default.toml")
    fx = re.search(r"^\[fx\]\n(.*?)^\[", cfg, re.M | re.S)
    assert fx
    assert re.search(r'^soften = "fine"', fx.group(1), re.M)
    assert re.search(r"^soften_intensity = 1\.0", fx.group(1), re.M)
    assert '# "soften.enable" = "on"' in cfg


def test_help_fits_the_tooltip():
    # The menu copies a row's help into 160 bytes (enhance_menu.c, struct
    # row): anything past 159 is cut.
    src = _read("src", "soften_mod.c")
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    table = re.sub(r"/\*.*?\*/", "", table, flags=re.S)
    # Adjacent literals are one C string: each help is the longest.
    texts = ["".join(re.findall(r'"([^"]*)"', m)) for m in re.findall(r'(?:"[^"]*"\s*)+', table)]
    helps = [t for t in texts if t.endswith(".")]
    assert len(helps) == 3
    for t in helps:
        assert len(t.encode()) <= 159, (t, len(t.encode()))


def test_names():
    names = _read("config", "names.toml")
    for n, kind in (
        ("gfx_focus_composite", "function"),
        ("focus_base_quad", "global"),
        ("focus_quad_stride", "value"),
        ("focus_quad_t0u", "value"),
        ("focus_quad_t1u", "value"),
    ):
        assert re.search(rf'name = "{n}"\nkind = "{kind}"', names), n
    assert re.search(r'name = "gfx_focus_composite"\nkind = "function"\naddr = 0x000A1B70', names)
    assert re.search(r'name = "focus_base_quad"\nkind = "global"\naddr = 0x001ECA20', names)


def test_main_registers_the_mod():
    src = _read("src", "main.c")
    assert "soften_mod()" in src
    n = int(re.search(r"mods\[(\d+)\];", src).group(1))
    assert n > src.count("_mod()) != NULL")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
