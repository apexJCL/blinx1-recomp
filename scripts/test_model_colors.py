#!/usr/bin/env python3
"""Tests for the model_colors mod (src/model_colors_mod.c; openspec change
model-colors-mod).

Checks that gfx_model_build is a hook slot by name and no longer wrapped in
recomp_manual.c, that the mod zeroes the specular slot by its names.toml
value in both releases, that the enable keeps its env and old key, that
the env rows, docs/env.md and config.default.toml agree, that the help fits
the menu's tooltip, that the goldens hold it on, that main.c registers
it, and that each release builds the mod sources (the CLI's names scan).

  python3 scripts/test_model_colors.py
  uv run pytest scripts/test_model_colors.py
"""

import os
import re
import sys

import pytest
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
MOD = ("src", "model_colors_mod.c")


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def _toml(*parts):
    with open(os.path.join(ROOT, *parts), "rb") as f:
        return tomllib.load(f)


def _name(doc, name):
    return next((r for r in doc["name"] if r["name"] == name), None)


def test_hook_slot_by_name_and_no_wrapper():
    assert "name:gfx_model_build" in _toml("game.toml")["mods"]["hook_functions"]
    manual = _read("src", "recomp_manual.c")
    # a function has one owner: a wrap here would be a second sub_X
    assert not re.search(r"XBR_(FN|GEN)\(gfx_model_build\)", manual)
    assert not os.path.exists(os.path.join(ROOT, "src", "fixes", "model_vertex_colors.c"))
    mod = _read(*MOD)
    assert "api->hook(XBR_VA(gfx_model_build), pre_build," in mod
    assert "XBOX_MOD_MEM32(s_api, slot_spec(c->esp)) = 0;" in mod
    assert "return esp - XBR_VAL(gfx_model_build_spec_slot);" in mod


def test_slot_placed_in_both_releases():
    ntsc = _toml("config", "names.toml")
    pal = _toml("config", "releases", "pal-v3.toml")
    assert _name(ntsc, "gfx_model_build")["addr"] == 0x000971F0
    assert _name(ntsc, "gfx_model_build_spec_slot")["value"] == 0x64
    assert _name(pal, "gfx_model_build")["addr"] == 0x00031230
    assert _name(pal, "gfx_model_build_spec_slot")["value"] == 0x20
    # the census's extras are NTSC's only: PAL leaves them unplaced
    for n in ("gfx_model_build_diff_slot", "gfx_model_index", "gfx_model_batch_count"):
        assert _name(ntsc, n), n
        assert _name(pal, n) is None, n


def test_enable_keeps_env_and_old_key():
    mod = _read(*MOD)
    assert 'k_alias[] = { "fix.model_vertex_colors", NULL };' in mod
    m = re.search(
        r'\[SET_ENABLE\] = \{ "enable", NULL, "RECOMP_FIX_MODEL_VERTEX_COLORS", k_alias,'
        r".*?XBOX_SET_BOOL, ENHANCE_LIVE, XBOX_SET_ENABLE, 1,",
        mod,
        re.S,
    )
    assert m  # on by default
    assert '"model_colors", init,' in mod


def test_env_rows_and_docs():
    env = _read("src", "env", "recomp_env_game.h")
    doc = _read("docs", "env.md")
    mod = _read(*MOD).split("\n")
    assert re.search(
        r'X\(FIX_MODEL_VERTEX_COLORS, CONFIG, "RECOMP_FIX_MODEL_VERTEX_COLORS", NULL,'
        r' "enhancements: mods.model_colors.enable',
        env,
    )
    assert re.search(r'X\(MODEL_COLORS_TRACE, TRACE, "model_colors",', env)
    assert re.search(r'X\(MODEL_COLORS_OBSERVE, DEBUG, "model_colors_observe",', env)
    for row, needle in (
        (
            r"^\| `RECOMP_FIX_MODEL_VERTEX_COLORS` \| `mods.\"model_colors.enable\"`",
            '"RECOMP_FIX_MODEL_VERTEX_COLORS"',
        ),
        (r"^\| \(none\) \| `model_colors` \|", "RENV_MODEL_COLORS_TRACE"),
        (r"^\| `model_colors_observe` \|", "RENV_MODEL_COLORS_OBSERVE"),
    ):
        m = re.search(row + r".*`src/model_colors_mod\.c:(\d+)` \|$", doc, re.M)
        assert m, row
        assert needle in mod[int(m.group(1)) - 1], (row, m.group(1))


def test_config_default_and_playing():
    assert '# "model_colors.enable" = true' in _read("packaging", "config.default.toml")
    assert "model_colors.enable" in _read("docs", "playing.md")


def test_golden_holds_it_on():
    assert _toml("game.toml")["golden"]["enhance_stock"]["mods.model_colors.enable"] == "on"
    # on is stock, so the mod keeps itself off the mods= token unless a
    # census keeps the stale word (observe), which is never a golden
    assert "api->active(&s_mod, s_observe);" in _read(*MOD)


def test_help_fits_the_tooltip():
    # The menu copies a row's help into 160 bytes (enhance_menu.c, struct
    # row): anything past 159 is cut.
    src = _read(*MOD)
    table = re.search(r"k_set\[SET_N\] = \{(.*?)\n\};", src, re.S).group(1)
    table = re.sub(r"/\*.*?\*/", "", table, flags=re.S)
    texts = ["".join(re.findall(r'"([^"]*)"', m)) for m in re.findall(r'(?:"[^"]*"\s*)+', table)]
    helps = [t for t in texts if t.endswith(".")]
    assert len(helps) == 1
    for t in helps:
        assert len(t.encode()) <= 159, (t, len(t.encode()))


def test_main_registers_the_mod():
    src = _read("src", "main.c")
    assert "model_colors_mod()" in src
    assert "fix.model_vertex_colors" not in src
    n = int(re.search(r"mods\[(\d+)\];", src).group(1))
    assert n > src.count("_mod()) != NULL")


def _names_scan():
    # The CLI the bootstrap fetched (external/, at game.toml's pin): its
    # scan is the one blinx1 analyze runs, so the test cannot drift from it.
    src = os.path.join(ROOT, "external", "xboxrecomp-cli", "src")
    if os.path.isdir(src) and src not in sys.path:
        sys.path.insert(0, src)
    return pytest.importorskip("xboxrecomp_cli.names")


@pytest.mark.parametrize(
    "release", [("config", "names.toml"), ("config", "releases", "pal-v3.toml")]
)
@pytest.mark.parametrize("source", [MOD, ("src", "wide_mod.c")])
def test_each_release_builds_the_mod(release, source):
    # check_sources stops analyze on a name a release lacks outside a plain
    # #if XBR_HAVE(name) block; PAL places no census name.
    names = _names_scan()
    have = {r["name"] for r in _toml(*release)["name"]}
    bad = [
        (line, form, name)
        for line, form, name, guards in names.uses(_read(*source))
        if name not in have and name not in guards
    ]
    assert not bad, bad
    for line, name, plain in names.have_uses(_read(*source)):
        assert plain, (line, name)


def test_mod_is_null_without_the_builder():
    mod = _read(*MOD)
    assert mod.index("#if XBR_HAVE(gfx_model_build)\n") < mod.index("#define MODEL_COLORS_BUILT")
    assert "#ifndef MODEL_COLORS_BUILT" in mod
    assert "#else /* no mod API" not in mod


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
