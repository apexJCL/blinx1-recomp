#!/usr/bin/env python3
"""Tests for packaging/config.default.toml (the parity audit; the
same checks as BLiNX 2's scripts/test_config_default.py where they apply).

The shipped default names menu.open, and the highest file that names an
action decides all of its bindings (the toolkit's docs/runtime/config.md,
"Host actions"). So the list must be the toolkit's four defaults, Back+L3
among them for hosts that never pass Guide on (SteamOS, the Xbox Game Bar
on Windows, Steam under Proton). The menu ships on (the user, 2026-10-27:
closed, it changes no frame or input) and the stats strip off. Every other
row the file sets is the toolkit's stock value, except the ones its header
names, so a player who copies a line gets the game as the Xbox ran it.

  python3 scripts/test_config_default.py
  uv run pytest scripts/test_config_default.py
"""

import os
import re
import sys

import pytest
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DEFAULT = os.path.join(ROOT, "packaging", "config.default.toml")
ACTIONS_C = os.path.join("src", "enhance", "enhance_actions.c")

TOOLKIT_MENU_OPEN = ["F10", "guide+a", "paddle1"]
CHORD = "back+left_thumb@400"

# The pad recordings' actions (pad-recording-ui R3): the toolkit's own
# defaults, listed so a player sees them and can move them.
PADREC_DEFAULTS = {"padrec.record": "F1", "padrec.play": "F2", "padrec.stop": "F5"}

# The toolkit's stock value of each row the file sets (the CLI template's
# config.default.toml), and the rows this game ships at another value on
# purpose: each has its reason beside it in the file and in its header.
STOCK = {
    "render.scale": 1,
    "render.aniso": 0,
    "render.snap_2d": False,
    "render.ao": False,
    "render.ao_strength": 1.5,
    "render.ao_radius": 20.0,
    "render.ao_suited": True,
    "display.aspect": "4:3",
    "display.movie": "black",
    "display.overscan": 0,
    "display.hud_aspect": "display",
    "display.hud_margin": 0,
    "present.filter": "nearest",
    "present.fullscreen": False,
    "present.surface": "auto",
    "present.vsync": "stock",
    "present.shader_lines": "auto",
    "audio.volume": 100,
    "overlay.stats": False,
    "overlay.ui_scale": 1.0,
    "storage.ram_cache": True,
    "system.language": "en",
    "fx.soften_intensity": 1.0,
}
NOT_STOCK = {
    "present.pacing": "sleep",  # frees a CPU core; no spin waits yet, so no effect
    "menu.enabled": True,  # the user, 2026-10-27
    "fx.soften": "fine",  # the user, 2026-11-07, the tracker item: stock at scale 1
    "input.pad_square_left": True,  # a round pad's diagonal as the keyboard's
}


def _load():
    with open(DEFAULT, "rb") as f:
        return tomllib.load(f)


def _get(cfg, dotted):
    table, key = dotted.split(".", 1)
    return cfg[table][key]


def test_menu_open_carries_the_chord():
    actions = _load()["input"]["actions"]
    assert actions["menu"]["open"] == TOOLKIT_MENU_OPEN + [CHORD]


def test_menu_ships_on_strip_off():
    cfg = _load()
    assert cfg["menu"]["enabled"] is True
    assert cfg["overlay"]["stats"] is False


def test_padrec_actions_listed_with_the_toolkit_defaults():
    actions = _load()["input"]["actions"]["padrec"]
    assert {f"padrec.{k}": v for k, v in actions.items()} == PADREC_DEFAULTS


def test_actions_share_no_key():
    # The game reads no key (the keyboard is off by default), so the only
    # clash is between the actions, or with F11, which the toolkit keeps for
    # the fullscreen hotkey (enhance_input.c reserved_use).
    actions = _load()["input"]["actions"]
    checked = [
        ("menu.open", actions["menu"]["open"]),
        ("overlay.stats", actions["overlay"]["stats"]),
    ]
    checked += [(f"padrec.{a}", v) for a, v in actions["padrec"].items()]
    used = {"f11": "the toolkit's fullscreen hotkey"}
    for name, v in checked:
        for binding in [v] if isinstance(v, str) else v:
            key = binding.split("@", 1)[0].lower()
            if "+" in key:
                continue  # a pad chord
            assert key not in used, f"{name} '{binding}' takes {used[key]}"
            used[key] = name


@pytest.mark.parametrize("key", sorted(STOCK))
def test_row_is_stock(key):
    assert _get(_load(), key) == STOCK[key]


@pytest.mark.parametrize("key", sorted(NOT_STOCK))
def test_named_exception(key):
    assert _get(_load(), key) == NOT_STOCK[key]


def test_every_row_is_accounted_for():
    # A new row is either stock or a named exception, never silent.
    cfg = _load()
    rows = set()
    for table, body in cfg.items():
        if table == "input":
            rows |= {f"input.{k}" for k, v in body.items() if not isinstance(v, dict)}
            continue
        rows |= {f"{table}.{k}" for k in body}
    assert rows == set(STOCK) | set(NOT_STOCK)


def _toolkit():
    for d in (
        os.path.join(ROOT, "external", "xboxrecomp"),
        os.path.join(ROOT, "..", "xboxrecomp"),
    ):
        if os.path.exists(os.path.join(d, ACTIONS_C)):
            return d
    return None


def test_toolkit_defaults_are_kept():
    tk = _toolkit()
    if not tk:
        pytest.skip("no toolkit checkout beside the game")
    with open(os.path.join(tk, ACTIONS_C), encoding="utf-8") as f:
        m = re.search(r"menu_open\[\]\s*=\s*\{([^}]*)\}", f.read())
    assert m, "menu_open[] not found in enhance_actions.c"
    tk_defaults = re.findall(r'"([^"]+)"', m.group(1))
    # The shipped line replaces the defaults whole, so it must keep every
    # one: the old three, or the four since the toolkit took Back+L3.
    assert tk_defaults in (TOOLKIT_MENU_OPEN, TOOLKIT_MENU_OPEN + [CHORD])
    shipped = _load()["input"]["actions"]["menu"]["open"]
    missing = [b for b in tk_defaults if b not in shipped]
    assert not missing, f"menu.open drops the toolkit's {missing}"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
