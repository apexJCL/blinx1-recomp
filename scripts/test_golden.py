#!/usr/bin/env python3
"""Tests for the golden scenarios' wiring (analysis/golden/golden.json):
each scenario's input script is a preset that src/pad_input.c compiles in
and game.toml [input] presets lists, since bench golden hands a scenario's
env to the host as words and an inline script with spaces would not reach
the game; and the stage1 route counts flips, not polls, from the stage
load on, since the load's stall adds wall-clock polls that differ by host.
pad_input.c needs the toolkit to compile, so these read its
source.

  python3 scripts/test_golden.py
  uv run pytest scripts/test_golden.py

Standard library only.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLDEN = os.path.join(ROOT, "analysis", "golden", "golden.json")
PAD = os.path.join(ROOT, "src", "pad_input.c")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def toml_presets():
    m = re.search(
        r"^\[input\][^\[]*?^presets\s*=\s*\[([^\]]*)\]",
        read(os.path.join(ROOT, "game.toml")),
        re.M | re.S,
    )
    assert m, "game.toml has no [input] presets"
    return re.findall(r'"([^"]+)"', m.group(1))


def c_presets():
    """{name: script} from pad_input.c's PRESETS, its macros expanded."""
    src = read(PAD)
    macros = {}
    for name, body in re.findall(r"#define (\w+) \\\n((?:.*\\\n)*.*\n)", src):
        macros[name] = body
    table = re.search(r"PRESETS\[\] = \{(.*?)\n\};", src, re.S).group(1)
    out = {}
    for name, body in re.findall(r'\{\s*"([\w-]+)",\s*(.*?)\},', table, re.S):
        body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
        for _ in range(3):
            body = re.sub(r"\b([A-Z_]{3,})\b", lambda m: macros.get(m.group(1), m.group(1)), body)
        out[name] = "".join(re.findall(r'"([^"]*)"', body))
    return out


def golden():
    return json.load(open(GOLDEN, encoding="utf-8"))


def test_scenarios_name_compiled_presets():
    compiled, listed = c_presets(), toml_presets()
    for name, sc in golden()["scenarios"].items():
        v = sc.get("env", {}).get("RECOMP_INPUT_SCRIPT", "")
        assert v.startswith("@") and " " not in v, f"{name}: script must be a preset: {v!r}"
        assert v[1:] in compiled, f"{name}: {v} is not in pad_input.c's PRESETS"
        assert v in listed, f"{name}: {v} is not in game.toml [input] presets"
    for p in listed:
        assert p[1:] in compiled, f"game.toml lists {p}, which pad_input.c lacks"


def test_wait_flips_step_parsed_and_run():
    src = read(PAD)
    assert 'word(&p, "flips")' in src
    assert re.search(r"case S_WAIT_FLIPS:.*usb_gamepad_flips\(\)", src)


def test_new_game_counts_flips_after_the_load():
    steps = [s.strip() for s in c_presets()["new-game"].split(";") if s.strip()]
    load = steps.index("tap A every 30p until open rd11.mit")
    after = steps[load + 1 :]
    assert after, "nothing after the load"
    # A press's hold (A/6p) may count polls: no load falls inside it.
    assert not any(s.startswith("wait polls") or re.search(r"every \d+p", s) for s in after), after
    assert any(s.startswith("wait flips") for s in after)


if __name__ == "__main__":
    for t in (
        test_scenarios_name_compiled_presets,
        test_wait_flips_step_parsed_and_run,
        test_new_game_counts_flips_after_the_load,
    ):
        t()
    print("ok")
    sys.exit(0)
