## Context

`gfx_model_build` (NTSC `sub_000971F0`, PAL `0x31230`) builds a model's
108-byte vertices from a 16-bit command stream at load. It has one caller,
`sub_0009C970` (the model load's builder). Its frame is `sub esp,0x7C` and
four pushes; commands 0x10-0x1F load the diffuse (bit 0, `[esp+0x2C]`) and
specular (bit 2, `[esp+0x28]`) locals. The prologue sets neither, and the
loop head (0x9729F) reads both before the first command. Per primitive
(cmd >= 0x40) `[esp+0x54]` is the specular unless the primitive has flag
0x200; it goes to each vertex's +0x18, and a nonzero one sets 0x100 on the
batch descriptor (`0x8EC460 + 0x20 * n`, +4, at 0x97788). The vertex
diffuse (+0x14) comes from `[esp+0x24]`, which takes the diffuse local
only for cmd 0x40 with no global override (`[0x8EC428] == -1`), else a mix
with the global; with `[0x661CCC]` set it comes from the source vertex.

## Decisions

### D1. A mod on a hook slot, not a wrapper
The user asked for a mod, default on. Hook slots by `names.toml` name
(`name:gfx_model_build`) give each release its own address, as the wide
mod's do. One owner per function, so the `recomp_manual.c` wrapper goes.
The pre zeroes `MEM32(esp - gfx_model_build_spec_slot)`: the hook's esp
is the caller's at entry (the return address on top), the same base the
wrapper used, so the fix lands where it did.

### D2. The switch is a bool, with the old key and env
`XBOX_SET_BOOL`, `ENHANCE_LIVE`, `XBOX_SET_ENABLE`, default 1, env
`RECOMP_FIX_MODEL_VERTEX_COLORS`, alias `fix.model_vertex_colors`. A bool
keeps the old env's `1`/`0`, `true`/`false`, `yes`/`no` and a file's
`fix.model_vertex_colors = false`; the `[ENHANCE]` line still prints
`on`/`off`. Live: the hook reads the toolkit's state per call, and the
models already built keep the colours they got (a switch takes effect at
the next load).

### D3. Goldens: idle to the token, held on by game.toml
`golden.py` refuses a run whose `mods=` token is not `none`. The fix is
the reference (it matches the hardware captures, and main's goldens run
with it since 94aeee5), so the mod calls `api->active(&mod, 0)` and stays
out of the token, as glow does in BLiNX 2. `game.toml [golden]
enhance_stock` adds `mods.model_colors.enable = on`, so a run with it off
is refused instead of silently compared.

### D4. The census lives in the mod, behind trace and debug keys
`RECOMP_TRACE=model_colors` adds a post hook and logs one line per call;
`RECOMP_DEBUG=model_colors_observe=1` skips the zeroing so the stack and
batches are the original's (the hook itself writes no guest stack). The
post reads the slots: unchanged means no command loaded them. In NTSC it
also counts the call's new batch descriptors with 0x100. The extra names
(`gfx_model_build_diff_slot`, `gfx_model_index`, `gfx_model_batch_count`,
`gfx_model_batches`, `gfx_model_vtx_count`, `gfx_model_vtx_buf`,
`gfx_model_vtx_bases`) are NTSC-only; PAL logs the specular words alone.
Each read sits in a helper under plain nested `#if XBR_HAVE(name)` lines,
with stubs otherwise, because the CLI's names scan counts a use as guarded
only there; the builder and its slot are guarded the same way, so a
release without them gets a NULL mod. Observe mode marks the mod active, so
its `mods=` token names it and a census run is never taken as a golden.

Known gap: the toolkit prints `[ENHANCE] mods.model_colors.enable=on`
from the settings before the mod's init, so a hook the toolkit refuses
(init returns 1) still reads as on in the log while the original runs.
Left as is: no toolkit change in this change.

### D5. The diffuse local stays as it is
The census found no vertex carrying a stale diffuse word, so the mod
leaves the diffuse local alone.

## Census

Runs: NTSC, Mac Metal, observe mode (fix off, original stack), 19 stages
from the stage select (cursors 0-3, 5, 7, ... 35, 39: one or more per
world, bosses, the last boss) plus the attract demo. Logs under
`runs/ITEM/census/`.

- **The builds don't depend on the scene.** `gfx_model_build` runs only in
  whole passes over the same 369 model slots: at boot, after the intro
  movie, when a stage starts from the select, and once more in the attract
  path. No stage builds its own; every run logs the same 1107 calls (1476
  in the attract run), word for word.
- **The stale word does depend on the pass.** At these call sites the
  specular local holds `0x003AE660` (a pointer) on passes 1 and 3 and
  `0x00000002` on passes 2 and 4. A stage started from the select keeps
  pass 3's (the cyan floater); the attract demo ends on pass 4's, whose
  specular is near black (blue byte 2), so the demo looks right by luck.
- **One model takes it.** Of the 134 calls per pass that have a stream, 38
  set no specular and 19 of those write vertices. Only slot 230 (stream
  `0x0159BA74`, section MDLEN: the 2-2 floater that turns into the spiker)
  has batches without flag 0x200: 146 of its 158 batches and 1934 of its
  2090 vertices get the stale word. The other 18 (slots 10, 11, 18, 20,
  26, 27, 41, 42, 75, 76, 84, 85, 92, 144, 159, 160, 231, 232) flag every
  primitive 0x200, so their specular is 0 whatever the stack holds.
- **The diffuse local never reaches a vertex.** 17 calls per pass set no
  diffuse; none writes a vertex with the stale word.
- **Fix on** (the default): slot 230 gets 0 batches with 0x100 and 0
  stale vertices; the log has `mods=none` and
  `mods.model_colors.enable=on`.
- **Visible**: the floater and the spiker it turns into (PC D3D11 A/B,
  `runs/ITEM/ab/ITEM-ab-spiker.png`): off washes the spiker pale
  cyan-white with a green cast, on keeps it saturated blue, as on
  hardware.
- PAL places none of the census names, so it was not surveyed; its
  builder and slot (0x31230, 0x20) are the same code.
