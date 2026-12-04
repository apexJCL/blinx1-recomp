## Context

`sub_000A1B70` draws the composite with DrawPrimitiveUP
(`sub_00133F00(6, 4, 0x1ECA20, 0x24)`): a four-vertex quad in `.data` at
`0x1ECA20`, stride 0x24, with position at +0, diffuse at +0x10, t0 at
+0x14 and t1 at +0x1C. t0.u is 0, 0, 640, 640 and t1.u is -1, -1, 639,
639; the vertex x starts at -0.5. Both stages sample the same texture,
`0x63FC10`, with a linear filter.

## D1. Why the ghost appears only upscaled

Linear texture coordinates are texels. The toolkit scales them by
`1 / width` of the host texture (`nv2a_ps_consts_rt`), so the 1-texel
offset becomes n host pixels at scale n. The game meant one pixel.

Measured on Metal at 3x (rd11, `runs/b1-bloom/mac/probe3`): the
horizontal-gradient correlation at lag 3 is 0.40 with the stock tap,
-0.02 with the tap at 0 and -0.02 at 1/3 texel (lag 1 then 0.56). The
vertical control stays near 0. The crop is.

## D2. Modes

For an offset d in texels (0 to 1), the second tap's bilinear sample
gives `(1 - d/2) F(x) + (d/2) F(x - 1)`, x in texels at the texture's
resolution. Upscaled by n with d·n <= 1, that is
`(1 - dn/2) F(x) + (dn/2) F(x - 1 host px)`, so fine at k = 1 is the
game's 0.5/0.5 on host pixels:

| mode | d at scale n |
| --- | --- |
| on | k |
| fine | k / n |
| off | 0 |

k is `fx.soften_intensity`, a multiplier on the offset. It is the
soften's strength with fine, or at scale 1; with on above 1x the tap
stays k·n host pixels away (3x, k = 0.5: `0.5 F(x) + 0.25 F(x-1) +
0.25 F(x-2)`), so it shortens the ghost rather than weakening it. With k = 1 and n = 1, fine gives d = 1: the
wrapper sees "nothing to move" and calls only the generated body, so the
1x frame is stock byte for byte, not merely close.

## D3. A wrapper on the composite, restored after

Only `sub_000A1B70` reads the quad, and DrawPrimitiveUP copies the
vertices into the pushbuffer before it returns, so the wrapper writes t1.u
before the call and puts the game's value back after (only where its own
value is still there). A vertex is moved only while t1 == t0 - 1, so
anything else the game puts there is drawn as is. The other quad in the
function (`0x1EC910`) is not touched.

## D4. The switch

As BLiNX 2's glow mod: `mods."soften.enable"` off means "the game's
soften, whatever `[fx]` says". The mod reports itself active only while
it changes the frame at the scale now (fine at 1x does not).

## D5. Backends

The offset is guest data, so D3D11 and Metal get the same draw. The CPU
renderer draws at 1x whatever `render.scale` says, but
`nv2a_host_render_scale()` still returns the configured scale, so with
`RECOMP_PB_BACKEND=cpu` and a scale above 1 fine draws a weaker soften
(at 3x, 5/6 and 1/6) instead of the game's. Outside the routine gates;
follow-up in tasks 4.1.

## D6. Measured

Horizontal-gradient correlation at lag 1 and lag 3 (host pixels), rd11
and a later stage, PC D3D11 native and Mac Metal:

| run | lag 1 | lag 3 |
| --- | --- | --- |
| D3D11 3x on (stock) | 0.01 to 0.11 | 0.35 to 0.39 |
| D3D11 3x fine | 0.46 to 0.49 | -0.07 to -0.09 |
| D3D11 3x off | 0.06 to 0.07 | -0.05 |
| Metal 3x fine | 0.56 | -0.01 |
| D3D11 1x on / fine / off | 0.28 / 0.27 / -0.07 | - |

At 1x, on and fine both log `mods=none` (the quad is not touched); off
logs `mods=soften`. Frames of two runs cannot be compared byte for byte:
BLiNX 1 runs diverge even in the deterministic mode (same script, other
scenes), so the 1x claim rests on the code path (D2) and the test.

## Risks

- The render scale is read on each call; a scale change takes effect on
  the next frame. The mod's on_frame rechecks it too, so the `mods=`
  state follows a live scale change from the menu.
- PAL v3 ships the same `[fx]` defaults with the mod compiled out, so
  every launch logs `[ENHANCE] unused key fx.soften` and
  `fx.soften_intensity` once each. Log noise only; placing the names
  ends it.
- PAL v3: no names yet, so the wrapper and the mod are compiled out
  (follow-up item).
