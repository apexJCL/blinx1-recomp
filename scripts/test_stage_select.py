#!/usr/bin/env python3
"""Tests for the stage_select mod (src/stage_select_logic.c,
src/stage_select.c). Compiles a small driver against stage_select_logic.c
and checks where a request opens the select, which indexes are blocked,
the d-pad step it reads, the cursor skip over 24..27 and 38, the cursor
it opens on, the UTF-16 label decode and the card's text. Also
checks that the env rows, docs/env.md, config.default.toml and the names
agree, that the help fits the menu's tooltip, and that main.c registers
the mod. With the dump in game_files, it checks the stage table the mod
relies on: 40 labels, every stage enabled but 38.

  python3 scripts/test_stage_select.py
  uv run pytest scripts/test_stage_select.py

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
#include <stdint.h>
#include "stage_select_logic.h"

int main(int argc, char **argv)
{
    /* argv steps:
     *   o:MODE:SUB:PAD  ssel_can_open (hex)
     *   s:MODE:SUB      ssel_in_select
     *   b:IDX           ssel_blocked
     *   p:EDGE:REP      ssel_step (hex bytes)
     *   f:NOW:DIR       ssel_cursor_fix, SSEL_UNSAFE
     *   r:CUR:STEP      ssel_cursor_pre, SSEL_UNSAFE
     *   g:NOW:DIR:STEP  ssel_cursor_guard, SSEL_UNSAFE
     *   m:CUR:STEP      a whole move: the guard, then the game's add and
     *                   its wrap; prints "pre landed"
     *   c:CUR:I0,I1..   ssel_open_cursor, the listed indexes disabled
     *   l:HEX:CAP       ssel_label of the UTF-16 bytes HEX into CAP bytes
     *   t:IDX:LABEL     ssel_card (its newlines as "|") */
    for (int i = 1; i < argc; i++) {
        char *a = argv[i];
        if (a[0] == 'o') {
            unsigned long m, s, p;
            sscanf(a, "o:%lx:%lx:%lx", &m, &s, &p);
            printf("%d\n", ssel_can_open((uint32_t)m, (uint32_t)s, (uint32_t)p));
        } else if (a[0] == 's') {
            unsigned long m, s;
            sscanf(a, "s:%lx:%lx", &m, &s);
            printf("%d\n", ssel_in_select((uint32_t)m, (uint32_t)s));
        } else if (a[0] == 'b') {
            printf("%d\n", ssel_blocked(atoi(a + 2)));
        } else if (a[0] == 'p') {
            unsigned e, r;
            sscanf(a, "p:%x:%x", &e, &r);
            printf("%d\n", ssel_step((uint8_t)e, (uint8_t)r));
        } else if (a[0] == 'f') {
            int n, d;
            sscanf(a, "f:%d:%d", &n, &d);
            printf("%d\n", ssel_cursor_fix(n, d, SSEL_UNSAFE));
        } else if (a[0] == 'r') {
            int c, st;
            sscanf(a, "r:%d:%d", &c, &st);
            printf("%d\n", ssel_cursor_pre(c, st, SSEL_UNSAFE));
        } else if (a[0] == 'g') {
            int n, d, st;
            sscanf(a, "g:%d:%d:%d", &n, &d, &st);
            printf("%d\n", ssel_cursor_guard(n, d, st, SSEL_UNSAFE));
        } else if (a[0] == 'm') {
            int c, st, pre, now;
            sscanf(a, "m:%d:%d", &c, &st);
            pre = ssel_cursor_guard(c, st, st, SSEL_UNSAFE);
            now = pre + st;   /* the handler's add, then its one wrap */
            if (now >= SSEL_STAGES)
                now -= SSEL_STAGES;
            if (now < 0)
                now += SSEL_STAGES;
            printf("%d %d\n", pre, now);
        } else if (a[0] == 'c') {
            uint32_t en[SSEL_STAGES];
            char *p = strchr(a + 2, ':');
            for (int k = 0; k < SSEL_STAGES; k++)
                en[k] = 1;
            for (p = p ? p + 1 : NULL; p && *p; ) {
                en[strtol(p, &p, 10)] = 0;
                if (*p == ',')
                    p++;
            }
            printf("%u\n", ssel_open_cursor((uint32_t)strtoul(a + 2, NULL, 10), en));
        } else if (a[0] == 'l') {
            uint8_t b[256];
            char out[256];
            char *h = a + 2, *c = strchr(h, ':');
            size_t n = (size_t)(c - h) / 2;
            for (size_t k = 0; k < n; k++)
                sscanf(h + 2 * k, "%2hhx", &b[k]);
            ssel_label(b, n, out, (size_t)atoi(c + 1));
            printf("[%s]\n", out);
        } else if (a[0] == 't') {
            char out[SSEL_TEXT];
            int idx;
            char *l;
            sscanf(a, "t:%d", &idx);
            l = strchr(a + 2, ':') + 1;
            ssel_card(idx, l, out, sizeof out);
            for (char *c = out; *c; c++)
                if (*c == '\n')
                    *c = '|';
            printf("%s\n", out);
        }
    }
    return 0;
}
"""


def _cc():
    return shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")


def _run(*steps):
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "t.c"), os.path.join(d, "t")
        with open(c, "w") as f:
            f.write(DRIVER)
        subprocess.run(
            [
                _cc(),
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-I",
                SRC,
                "-o",
                exe,
                c,
                os.path.join(SRC, "stage_select_logic.c"),
            ],
            check=True,
        )
        out = subprocess.run([exe, *steps], check=True, capture_output=True, text=True)
    return out.stdout.split("\n")[:-1]


needs_cc = pytest.mark.skipif(_cc() is None, reason="no C compiler")

TITLE = 0x81


@needs_cc
def test_opens_only_at_the_main_menu_with_a_pad():
    rows = _run(
        f"o:{TITLE:x}:1:0",
        f"o:{TITLE:x}:1:3",
        f"o:{TITLE:x}:1:4",  # no pad bound
        f"o:{TITLE:x}:0:0",  # PRESS START
        f"o:{TITLE:x}:2:0",  # already open
        f"o:{TITLE:x}:a:0",  # the fade after a pick
        "o:1:1:0",  # the title before its init ran
        "o:84:1:0",  # a stage
    )
    assert rows == ["1", "1", "0", "0", "0", "0", "0", "0"]


@needs_cc
def test_in_select():
    assert _run(f"s:{TITLE:x}:2", f"s:{TITLE:x}:1", "s:84:2", "s:1:2") == ["1", "0", "0", "0"]


@needs_cc
def test_skips_the_boss_rushes_and_38_only():
    idx = (-1, 0, 23, 24, 25, 26, 27, 28, 37, 38, 39, 40, 63, 64)
    rows = _run(*[f"b:{i}" for i in idx])
    assert rows == ["1" if i in (24, 25, 26, 27, 38) else "0" for i in idx]


@needs_cc
def test_step_reads_the_handlers_bits():
    # 0x794E4: edge 1/2/4/8 = -4/+4/-1/+1, repeat 4/8/2/1 the same.
    rows = _run("p:0:0", "p:1:0", "p:2:0", "p:4:0", "p:8:0")
    assert rows == ["0", "-4", "4", "-1", "1"]
    assert _run("p:0:4", "p:0:8", "p:0:2", "p:0:1") == ["-4", "4", "-1", "1"]
    # Separate ifs: one frame sums them, and edge or repeat count once.
    assert _run("p:a:0", "p:5:0", "p:3:0", "p:8:1", "p:f:f", "p:f0:f0") == [
        "5",
        "-5",
        "0",
        "1",
        "0",
        "0",
    ]


def _moves(*pairs):
    return [tuple(int(v) for v in r.split()) for r in _run(*[f"m:{c}:{s}" for c, s in pairs])]


@needs_cc
def test_the_run_of_four_from_both_sides():
    # Right from 23 lands on 28, left from 28 on 23: the game's own step
    # does the move from a cursor the mod placed one short of it.
    assert _moves((23, 1), (28, -1)) == [(27, 28), (24, 23)]
    # The rows: down from 20 and 21 skip the run to 28; up from 28..31
    # skip it back to 23.
    assert [m[1] for m in _moves((20, 4), (21, 4), (22, 4), (23, 4))] == [28, 28, 28, 28]
    assert [m[1] for m in _moves((28, -4), (29, -4), (30, -4), (31, -4))] == [23, 23, 23, 23]
    # Moves that stay clear are left alone.
    assert _moves((22, 1), (29, -1), (16, 4), (32, -4)) == [(22, 23), (29, 28), (16, 20), (32, 28)]


@needs_cc
def test_entry_38():
    # 38 is skipped from either side, by a step of 1 or a row.
    assert _moves((37, 1), (39, -1), (34, 4)) == [(38, 39), (38, 37), (35, 39)]
    # Up from 2 wraps to 38, which is skipped down to 37; up from 3 is 39.
    assert _moves((2, -4), (3, -4)) == [(1, 37), (3, 39)]


@needs_cc
def test_wrap_past_39():
    # The game's one wrap mod 40 after the add.
    assert _moves((39, 1), (0, -1), (36, 4), (39, 4), (1, -4)) == [
        (39, 0),
        (0, 39),
        (36, 0),
        (39, 3),
        (1, 37),
    ]
    # 37 to the right skips 38 and lands on 39; again it wraps to 0.
    assert _moves((37, 1), (39, 1)) == [(38, 39), (39, 0)]


@needs_cc
def test_fix_and_guard():
    # A cursor already on a skipped entry (a poke) moves in the last way.
    assert _run("f:24:1", "f:24:-1", "f:27:1", "f:26:-1", "f:38:1", "f:38:-1", "f:12:1") == [
        "28",
        "23",
        "28",
        "23",
        "39",
        "37",
        "12",
    ]
    # Out of range: left alone.
    assert _run("f:-1:1", "f:40:1", "r:40:1", "r:-1:1", "r:12:0") == ["-1", "40", "40", "-1", "12"]
    # The guard fixes first, then places for the step: from a poked 24,
    # right is placed at 28 and lands on 29, left at 23 and lands on 22.
    assert _run("g:24:1:1", "g:24:-1:-1", "g:38:1:0") == ["28", "23", "39"]


@needs_cc
def test_open_cursor():
    rows = _run("c:12", "c:0", "c:39", "c:24", "c:27", "c:38", "c:40", "c:4294967295", "c:5:5")
    assert rows == ["12", "0", "39", "0", "0", "0", "0", "0", "0"]


def _u16(s):
    return s.encode("utf-16-le").hex()


@needs_cc
def test_label_decode():
    rows = _run(
        f"l:{_u16('rd1 pelura1')}0000:64",
        f"l:{_u16('rd10-1(ending)')}:64",  # no NUL: the whole field
        f"l:{_u16('abcdef')}:4",  # cut to the buffer, NUL kept
        f"l:{_u16('a')}e9004200:64",  # é is not ASCII
        "l:00004100:64",  # empty
        f"l:{_u16('ab')}41:64",  # an odd byte at the end is dropped
    )
    assert rows == ["[rd1 pelura1]", "[rd10-1(ending)]", "[abc]", "[a?B]", "[]", "[ab]"]


@needs_cc
def test_card():
    rows = _run("t:12:rd4 kortam1", "t:0:rd1 pelura1", "t:39:last boss")
    assert rows == [
        "Stage select|12 rd4 kortam1",
        "Stage select|0 rd1 pelura1",
        "Stage select|39 last boss",
    ]


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def test_card_fits_its_buffer():
    # The longest card: a two-digit index and a label of 31 characters (the
    # mod's buffer, SSEL_LABEL_BYTES / 2 with its NUL), within SSEL_TEXT
    # and the card's 120-byte lines (mod.h).
    hdr = _read("src", "stage_select_logic.h")
    text = int(re.search(r"#define SSEL_TEXT\s+(\d+)", hdr).group(1))
    lab = int(re.search(r"#define SSEL_LABEL_BYTES\s+0x([0-9A-Fa-f]+)", hdr).group(1), 16)
    longest = "Stage select\n39 " + "x" * (lab // 2 - 1)
    assert len(longest) + 1 <= text
    assert all(len(line) <= 120 for line in longest.split("\n"))
    src = _read("src", "stage_select.c")
    assert "s_shown[SSEL_TEXT]" in src
    assert "name[SSEL_LABEL_BYTES / 2]" in src


ROWS = (
    ("RECOMP_STAGE_SELECT", "stage_select.enable"),
    ("RECOMP_STAGE_SELECT_KEY", "stage_select.open"),
)


def test_env_rows_and_docs():
    env = _read("src", "env", "recomp_env_game.h")
    doc = _read("docs", "env.md")
    mod = _read("src", "stage_select.c").split("\n")
    cfg = _read("packaging", "config.default.toml")
    for var, key in ROWS:
        assert re.search(rf'X\(\w+,\s+CONFIG, "{var}",', env), var
        assert key in env, key
        m = re.search(rf"^\| `{var}` \|.*`src/stage_select\.c:(\d+)` \|$", doc, re.M)
        assert m, var
        assert f'"{var}"' in mod[int(m.group(1)) - 1], (var, m.group(1))
    assert 'mods."stage_select.enable"' in doc
    assert '# "stage_select.enable" = "off"' in cfg


def test_off_by_default():
    # The switch's default is 0, "off": no golden sees the mod.
    src = _read("src", "stage_select.c")
    row = re.search(r"\[SET_ENABLE\] = \{.*?k_offon \}", src, re.S)
    assert row
    assert "XBOX_SET_ENUM, ENHANCE_LIVE, XBOX_SET_ENABLE, 0, 0, 0, 0, k_offon" in row.group(0)


def test_details_explain_refused_entries():
    # The user's words, verbatim in the descriptor's summary.
    src = _read("src", "stage_select.c")
    body = re.search(r"k_desc = \{\n.*?\"Stage select\",\n((?:\s*\"[^\"]*\"\n?)+),", src, re.S)
    assert body
    text = "".join(re.findall(r'"([^"]*)"', body.group(1)))
    assert (
        "If you cannot select an entry (gets skipped over), it's because the entry"
        " has been tested to be broken/unusable" in text
    )


def test_help_fits_the_tooltip():
    # The menu copies a row's help into 160 bytes (enhance_menu.c, struct
    # row): anything past 159 is cut.
    src = _read("src", "stage_select.c")
    body = re.search(r'"Stage select",\n((?:\s*"[^"]*"\n?)+),', src)
    assert body
    text = "".join(re.findall(r'"([^"]*)"', body.group(1)))
    assert len(text.encode()) <= 159, len(text.encode())
    # The user's note, the whole help as in cat's debug_menu.
    assert text == (
        "If you cannot select an entry (gets skipped over), it's because the entry"
        " has been tested to be broken/unusable."
    )


NAMES = (
    "game_mode",
    "title_substate",
    "pad_index",
    "stage_cursor",
    "stage_enable",
    "stage_labels",
    "pad_states",
    "pad_dpad_edge",
    "pad_dpad_repeat",
)


def test_names_present_in_every_map():
    names = _read("config", "names.toml")
    pal = _read("config", "releases", "pal-v3.toml")
    src = _read("src", "stage_select.c")
    for n in NAMES:
        assert f'name = "{n}"' in names, n
        assert f'name = "{n}"' in pal, n
        assert f"#if XBR_HAVE({n})" in src, n


def _entry(text, name):
    m = re.search(rf'name = "{name}"\n(.*?)(?:\n\n|\Z)', text, re.S)
    assert m, name
    return m.group(1)


PAL = {
    "game_mode": (0x0051A0FC, 0x0050AADC),
    "title_substate": (0x009F6770, 0x009E82B0),
    "pad_index": (0x003FACAC, 0x003EAB90),
    "stage_cursor": (0x0051A568, 0x0050AF48),
    "stage_enable": (0x001E8308, 0x001D2338),
    "stage_labels": (0x001E78F8, 0x001D1928),
    "pad_states": (0x003F09C0, 0x003E08A0),
}

PAL_VALUES = {"pad_dpad_edge": 0x9A, "pad_dpad_repeat": 0xCE}


def test_pal_values():
    pal = _read("config", "releases", "pal-v3.toml")
    for n, (ref, addr) in PAL.items():
        e = _entry(pal, n)
        assert re.search(rf"^ref = 0x{ref:08X}$", e, re.M), n
        assert re.search(rf"^addr = 0x{addr:08X}$", e, re.M), n
        assert 'verdict = "reviewed"' in e, n
    names = _read("config", "names.toml")
    for n, v in PAL_VALUES.items():
        e = _entry(pal, n)
        assert re.search(rf"^value = 0x{v:X}$", e, re.M), n
        assert 'verdict = "reviewed"' in e, n
        assert re.search(rf"^value = 0x{v:X}$", _entry(names, n), re.M), n


def test_the_tables_are_never_written():
    # Design D3: the skip moves the cursor only; stage_enable stays stock.
    src = _read("src", "stage_select.c")
    assert not re.search(r"XBOX_MOD_MEM32\(s_api, enable_va", src)
    assert "s_saved" not in src


def test_off_with_the_select_up_goes_back_to_the_menu():
    # Design D3: off live, the select would be left unguarded, so on_enable
    # writes the main menu when the select shows.
    src = _read("src", "stage_select.c")
    body = re.search(r"static void on_enable\(.*?\n\}", src, re.S)
    assert body
    b = body.group(0)
    assert "if (!on && s_api->mem" in b
    assert "ssel_in_select(rd(XBR_VA(game_mode)), rd(XBR_VA(title_substate)))" in b
    assert "XBOX_MOD_MEM32(s_api, XBR_VA(title_substate)) = SSEL_SUB_MENU;" in b


def _xbe_reader(path):
    with open(path, "rb") as f:
        d = f.read()
    base = struct.unpack_from("<I", d, 0x104)[0]
    n = struct.unpack_from("<I", d, 0x11C)[0]
    sh = struct.unpack_from("<I", d, 0x120)[0] - base
    secs = [struct.unpack_from("<IIIIII", d, sh + i * 56)[1:5] for i in range(n)]

    def at(va, size):
        for v, _vs, raw, rs in secs:
            if v <= va and va + size <= v + rs:
                return d[raw + va - v : raw + va - v + size]
        raise KeyError(hex(va))

    return at


DUMPS = (
    ("game_files", 0),
    (os.path.join("..", "blinx1_pal", "game_files"), 1),
)


@pytest.mark.parametrize("where,col", DUMPS)
def test_the_dump_has_the_table_the_mod_expects(where, col):
    xbe = os.path.join(ROOT, where, "default.xbe")
    if not os.path.isfile(xbe):
        pytest.skip("no dump at " + where)
    at = _xbe_reader(xbe)
    en = struct.unpack("<40I", at(PAL["stage_enable"][col], 160))
    # Release-specific dumps: only the one this map is for is checked.
    if en.count(1) + en.count(0) != 40:
        pytest.skip("not this release's dump")
    assert [i for i, v in enumerate(en) if v != 1] == [38]
    labels = [
        at(PAL["stage_labels"][col] + 0x40 * i, 0x40).decode("utf-16-le").split("\0")[0]
        for i in range(40)
    ]
    assert labels[0] == "rd1 pelura1"
    assert [labels[i] for i in range(24, 28)] == [f"bossrush {k}" for k in range(1, 5)]
    assert labels[38] == "-----" and labels[39] == "last boss"
    assert all(0 < len(s) < 32 and s.isascii() for s in labels)


def test_main_registers_the_mod():
    src = _read("src", "main.c")
    assert "stage_select_mod()" in src
    m = re.search(r"mods\[(\d+)\];", src)
    assert m
    # One slot per mod and the NULL that ends the table.
    assert int(m.group(1)) >= src.count("_mod()) != NULL") + 1


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
