# Environment variables

The runtime reads every variable through one table, `RECOMP_ENV_KEYS` in the
toolkit's `src/platform/recomp_env.h`, once at startup; the toolkit's own keys
are documented there (`RECOMP_TRACE=help` or `RECOMP_DEBUG=help` prints the
whole table). This page lists only this game's own keys, defined in
`src/env/recomp_env_game.h`, which the toolkit table pulls in through its
`RECOMP_ENV_GAME_KEYS` hook (CMakeLists.txt sets `RECOMP_ENV_HAVE_GAME_KEYS`
on the `recomp_env` target).

Tiers as in the toolkit: config keys are their own variables, trace keys go
in `RECOMP_TRACE=...`, debug keys in `RECOMP_DEBUG=...`.

## Toolkit defaults this game changes

`RECOMP_ENV_GAME_DEFAULTS` in `src/env/recomp_env_game.h` sets these toolkit
keys when neither the variable nor its old spelling is set; setting the
variable still wins.

| Name | Default here | Why |
|---|---|---|
| `RECOMP_DISPATCH_GATE` | `1` | DirectSound guards its voice lists with raised IRQL alone, which parallel guest threads break: a corrupted list hangs the game at raised IRQL |
| `RECOMP_STORAGE_RAM_CACHE` | `1`, through `storage.ram_cache = true` in `packaging/config.default.toml` and the toolkit's own default (on for every game since the tracker item), not this table | the game rewrites a ring of 300 cache files of 1.9 MB each, about 7 GB of host writes an hour; in memory it costs up to the stock 750 MB cap of RAM and writes nothing. It is a config default, not a `RECOMP_ENV_GAME_DEFAULTS` row, because a value from that row counts as the environment and would beat `ram_cache = false` in `config/config.toml` |

## Toolkit keys the launcher sets

| Name | Meaning | Read at |
|---|---|---|
| `RECOMP_HDD_DIR` | the emulated hard disk: partition images, `TitleData/`, `UserData/`, `Cache/` and the UDATA/TDATA saves. An installed game's launcher sets it to the `hdd/` folder in the game's data folder. Unset, the toolkit's save root, one per title: `%LOCALAPPDATA%\xboxrecomp\<title id>` (inside the Wine prefix under Proton) or `$XDG_DATA_HOME/xboxrecomp/<title id>` (`~/.local/share/xboxrecomp/<title id>`) elsewhere, the id from the XBE certificate as 8 lower-case hex digits. Older toolkits shared `<data>/xboxrecomp` among all games; the first run with the per-title root copies this title's `UDATA/<title id>` and `TDATA/<title id>` from there once (a `.legacy-saves` marker records it) and leaves the shared root untouched; a copy that fails writes no marker and a `.legacy-saves-failed-<UDATA|TDATA>` note, and the next run tries again while that folder in the new root is missing or empty; once the player has saved into it, it is never overwritten and each run logs that the old saves wait in the shared root for a copy by hand (then delete the note); caches and partition images start empty. The copy is skipped with `RECOMP_SAVE_DIR` set. Each title sees only its own root, so another title's `UDATA` (a prequel save a game may look for to unlock a bonus) is hidden unless both games get the same `RECOMP_HDD_DIR`. | `src/main.c:725`, `toolkit:src/kernel/kernel_path.c` |
| `LOG_KEEP` | how many game logs (`logs/game-*.log`) the launcher keeps, the new run's included: before a run it deletes the oldest so that `LOG_KEEP - 1` remain (default `10`; empty is the default; `1` or less leaves only the new one). Set in `launch.env.default`; the player's `config/launch.env` or the environment wins. The shell launchers read it themselves; the iPadOS and Android entries read it through the toolkit's `recomp_env` config row | `packaging/macos/BLiNX1.in`, `toolkit:src/platform/ios_host.m`, `toolkit:src/platform/android_host.c` |

### iPadOS

There is no launcher script on iPadOS: the toolkit's entry
(`src/platform/ios_host.m`) does its work before `src/main.c` reads the
environment. It applies `Documents/config/launch.env`, then the app's
`launch.env.default` (from `packaging/ios/launch.env.default.ios`). Each key
is set only when it is unset, so an Xcode scheme or `devicectl
--environment-variables` beats both files, and the player's file beats the
defaults. Then it sets `RECOMP_GAME_FILES=Documents/game_files`,
`RECOMP_HDD_DIR=Documents/hdd`, `RECOMP_CONFIG=Documents/config/config.toml`
and `RECOMP_STDIO_LOG=Documents/logs/game-<time>.log`, each also only when
unset. It keeps the newest `LOG_KEEP` game logs and starts the game in
`Documents/logs`. iPadOS always presents on the display's refresh, so
`RECOMP_PRESENT_VSYNC=0` does nothing there. `LOG_KEEP` is now a toolkit
config row (above), so the entry reads it through `recomp_env` like every
other key; no other key is new.

### Android

There is no launcher script on Android either: the toolkit's entry
(`src/platform/android_host.c`, the title's `SDL_main` in `libmain.so`) does
the same work in the app's external files dir
(`/sdcard/Android/data/<package>/files`, the app's internal files dir when
there is no external storage). Its keys come in this order, each set only
when unset: the `xbr.env` intent extra (`KEY=value` lines; `adb shell am
start ... --es xbr.env '...'` or `blinx1 android run --env`, applied by the
app's activity before the game starts), then `files/config/launch.env`,
then the app's `launch.env.default` (from
`packaging/android/launch.env.default.android`). That default leaves
`RECOMP_PB_BACKEND` unset, so the build picks the renderer: OpenGL ES
(`gles`) where the device has ES 3, else the CPU renderer (`cpu`, with
one `[GPU]` line). Then it sets `RECOMP_GAME_FILES=files/game_files`,
`RECOMP_HDD_DIR=files/hdd`, `RECOMP_CONFIG=files/config/config.toml` and
`RECOMP_STDIO_LOG=files/logs/game-<time>.log`, keeps the newest `LOG_KEEP`
logs and starts the game in `files/logs`. No key is new.

## Config

| Name | Meaning | Read at |
|---|---|---|
| `RECOMP_INPUT_SCRIPT` | scripted pad on port 1: `@preset` (`@skip-intro`: START through the logos, ends idle on the title; `@attract`: the same, then waits for the attract demo; `@new-game`: the same, then New Game on the first data box, the prologue skipped, into stage 1-1 past its two banners and a 60-flip diagonal run, the golden scenario `stage1`), a file of steps, or an inline script (`wait open microsoft.sfd; tap START until open h_title02a.sfd`); grammar in `src/pad_input.c`. A script turns the host pads and the keyboard and mouse off unless the environment names them | `src/pad_input.c:812` |
| `RECOMP_INPUT_STRICT` | `1`: a script that does not parse, or names an unknown preset, ends the run with exit status 2 before the guest starts | `src/pad_input.c:832` |
| `RECOMP_HOST_PAD` | `0`/`1`: host gamepads in or out. Unset: in, unless `RECOMP_INPUT_SCRIPT` is set. The first host pad up drives port 1 whatever its XInput or SDL slot, later ones the next free ports, a replugged one its old port; the first pad pressed takes the lowest port held by one never pressed, such as Steam's inert virtual pad (`[INPUT] ... pads=slot:port`, `active=`). A pad pulled from the host is pulled from the title | `src/pad_input.c:846` |
| `RECOMP_DRAW_DISTANCE` | `mods."draw_distance.enable"`: `off` (stock) or `on`; enhancements layer only. `on` turns on the `draw_distance` mod (`src/draw_distance.c`, openspec change draw-distance-mod): the game's far object cutoff, the constant `gfx_far_cull_dist` (`config/names.toml`; `0x1D7394` in NTSC, 400) that `gfx_sphere_visible` compares with the near side of each bounding sphere, becomes `400 x distance`. Written only over the stock value; a foreign change stops the mod for the run; turning it off or exiting puts 400 back. Set by env, the setting is read-only on the Mods page | `src/draw_distance.c:48` |
| `RECOMP_DRAW_DISTANCE_SCALE` | `mods."draw_distance.distance"`: `1` to `4` in steps of `0.25` (default `2`), the cutoff as a multiple of 400; out of range is clamped and snapped with one `[MOD]` line. The further objects are drawn, the more draws each frame: about 2 ms a frame on the Steam Deck (D3D11 under Proton) at `1.5` | `src/draw_distance.c:52` |
| `RECOMP_DIAG_CLAMP` | `mods."diag_clamp.enable"`: `off` (stock) or `on`; enhancements layer only. `on` turns on the `diag_clamp` mod (`src/diag_clamp.c`, openspec change diagonal-speed-clamp): after each `pad_poll_frame`, the left stick of each of the four pad states (`pad_states`, `config/names.toml`) is scaled by 1 / max(1, length), so the player's run speed, (length - 0.4) x 5/3, stops at 1 and a diagonal runs as fast as straight ahead, as in BLiNX 2. Without it the keyboard's and a square-gate stick's diagonals run at 1.69 (Full Diagonal Movement). The angle and the right stick are the game's. It wins over the toolkit's `input.pad_square_left`, which runs before it, in the pad map. A diagonal tapped from the centre no longer passes the game's shake test (a move over 1.0 in a frame); demo and replay input skips the clamp. Also on the menu's Mods page, as "Clamp diagonal speed"; set by env, the setting is read-only there | `src/diag_clamp.c:66` |
| `RECOMP_SPEED_READOUT` | `mods."speed_readout.enable"`: `off` (stock) or `on`; enhancements layer only. `on` turns on the `speed_readout` mod (`src/speed_readout.c`, openspec change speed-readout), a debug readout: each mod frame it reads the player's run speed, the float at `[player_ptr]` + `player_run_speed` (`config/names.toml`; `0x4FB244` + `0x30` in NTSC) that `sub_000D3D50` stores as (stick length - 0.4) x 5/3, and shows it on the mod status card at the top left as `now` and `peak`, the top of the last 30 polls (about a second in an NTSC stage, 1.2 s PAL). 1.00 is a full straight push; a diagonal at full tilt reaches 1.69 on the keyboard and on a pad with `input.pad_square_left` (on by default) (1.00 with `RECOMP_DIAG_CLAMP`); with it off, a round pad's diagonal stays at 1.00. `now -` (a null, misaligned or out-of-RAM pointer, or a value that is not a speed) shows only before the first stage: from then on the pointer stays on a static player object, so outside a stage the card shows the last value. The card needs the menu enabled (closed is fine): with `RECOMP_MENU=0` the toolkit draws no status card. It only reads guest memory. Also on the menu's Mods page, as "Speed readout"; set by env, the setting is read-only there | `src/speed_readout.c:51` |
| `RECOMP_SOFTEN` | `fx.soften`: `on` (stock), `fine` (the default, see below) or `off`; enhancements layer only. The game's full-frame soften (the `soften` mod, `src/soften_mod.c`, openspec change soften-mod): each frame `gfx_focus_composite` (`config/names.toml`; `sub_000A1B70` in NTSC) copies the scene's 640x480 texture to the back buffer as 0.5 x t0 + 0.5 x t1, with t1 one texel to the left (the quad `focus_base_quad`, `0x1ECA20`), a two-tap horizontal blur over the whole picture. The texture's coordinates are guest texels, so at `render.scale` n the second tap lands n host pixels away, a half-weight ghost. `fine` moves it to 1/n texel, one host pixel: the frame is stock, byte for byte, at scale 1. `off` draws a plain copy. `fine` ships as the default, an exception to stock defaults (the user, 2026-11-07). Applied only while `mods."soften.enable"` is `on` (the default); also on the menu's Mods page as "Soften filter", live; set by env, the setting is read-only there | `src/soften_mod.c:61` |
| `RECOMP_SOFTEN_INTENSITY` | `fx.soften_intensity`: `0` to `1` in steps of `0.05` (default `1`, the game's): the multiplier k on the tap's offset. The wrapper moves t1's u to t0 - d for the call, d = k for `on` and k/n for `fine` at scale n, so the texture's linear filter gives (1 - d/2) x F(x) + (d/2) x F(x - 1), x in texels at the texture's resolution; `0` is the same as `RECOMP_SOFTEN=off`. k scales the tap's offset: with `fine`, or at scale 1, it is the soften's strength (0.5 half of it); with `on` above 1x the tap stays k x n host pixels away, so k shortens the ghost rather than weakening it | `src/soften_mod.c:65` |
| `RECOMP_FIX_MODEL_VERTEX_COLORS` | `mods."model_colors.enable"` (was `fix.model_vertex_colors`, still read): `on` (the default) or `off` (`1`/`0`, `true`/`false`, `yes`/`no`; a bool in the file); enhancements layer only. `gfx_model_build` (`config/names.toml`; `sub_000971F0` in NTSC) writes a model's vertices from its command stream and leaves the specular colour local (`[esp+0x28]`) unset; a stream with no specular command stamps the stale stack word into the specular colour of its vertices, which the vertex shader lights. The Xbox's stack holds a near-zero word there and ours a pointer (`0x003AE660` on stage 2-2), so the 2-2 floater's body came out cyan with a black blotch on its underside in side poses. The `model_colors` mod (`src/model_colors_mod.c`, openspec change model-colors-mod) hooks the function (game.toml `[mods]`) and zeroes the local before the body runs; a stream that sets the colour is unchanged. A fix for a bug the Xbox hides, so on by default, an exception to opt-in; `off` runs the original. On is the goldens' reference (game.toml `[golden] enhance_stock`), so the `mods=` line never lists it and a run with it off is not a golden. Also on the menu's Mods page as "Model colour fix", live, though models are built at load, so a change applies from the next stage load; set by env, the setting is read-only there | `src/model_colors_mod.c:84` |
| `RECOMP_WIDE_FIX` | `mods."wide.enable"`: `on` or `off`; enhancements layer only. The switch follows `display.aspect` (openspec change wide-follows-aspect): on whenever the aspect is wider than 4:3, off at 4:3; the key in a user file is ignored with one `[MOD]` line, and the Mods page shows it read-only ("set by display.aspect"). This variable still forces it either way, for A/B runs. With a toolkit before `XBOX_SET_FOLLOWS_ASPECT` it is an ordinary switch, `on` by default. The `wide` mod (`src/wide_mod.c`, openspec change wide-mod) on a `display.aspect` wider than 4:3: `gfx_sphere_visible` (`config/names.toml`; `sub_0009AD80` in NTSC), the bounding-sphere test, runs with the projection's `_11` (`cam_proj_11`) scaled by (4/3)/aspect, so objects are kept out to the padded edges instead of popping in at the 4:3 one, with one `[HORCULL]` line (`mods."wide.cull"`); and the 2D records `gfx_lens_flare` (`sub_00096BB0`) queues get their z one ulp up, off the toolkit's HUD layer, so a flare is not cut at the 4:3 columns (`mods."wide.flare"`); and the 2D records `gfx_shutter` (`sub_000A91C0`), the NOW LOADING metal frame and its fade, queues get their x scaled by aspect/(4/3) about the screen's centre and their z 64 ulps up, so the frame closes over the whole wide frame instead of the 4:3 middle (`mods."wide.frame"`). All three on by default; cull and flare are the behaviour shipped before the tracker item. At 4:3 it is off and not inited, and the `mods=` line leaves it out. Also on the menu's Mods page as "Wide screen fixes"; the parts are live; set by env, a setting is read-only there | `src/wide_mod.c:122` |
| `RECOMP_STAGE_SELECT` | `mods."stage_select.enable"`: `off` (stock) or `on`; enhancements layer only. `on` turns on the `stage_select` mod (`src/stage_select.c`, openspec change stage-select-mod): its page on the menu's Mods page gets an "Open the stage select" row that, at the title's main menu (`game_mode` 0x81, `title_substate` 1, `config/names.toml`), opens the developers' stage select, the title's screen 2 that no retail path reaches: `title_substate` = 2, the cursor `stage_cursor` kept when it starts a stage, else 0. The d-pad picks, A or START starts, B goes back to the main menu. The cursor skips over the boss rushes (24 to 27), which hang on NOW LOADING, and 38 (`-----`, not in the game), as cat's debug_menu does: before the select's handler runs, the mod reads the same d-pad bytes (`pad_states`, `pad_dpad_edge`, `pad_dpad_repeat`) and, for a step that would land on one of them, puts `stage_cursor` one step short of the next safe entry in the way it moves, so the game's own step lands there. `stage_enable` is never written. Switched off while the select shows, the mod puts the title back on its main menu (`title_substate` 1), so no unguarded select stays up. The status card at the top left names the stage under the cursor from `stage_labels` (retail draws no names). The writes happen on the guest thread; elsewhere the row only says where to go. Off, nothing is read or written. Also on the menu's Mods page, as "Stage select"; set by env, the setting is read-only there | `src/stage_select.c:93` |
| `RECOMP_STAGE_SELECT_KEY` | the `stage_select.open` host action's bindings (`[input.actions]`, unbound by default), as a comma list (`F7,guide+x`) that replaces them: opens the stage select at the main menu like the menu row | `src/stage_select.c:103` |

## Trace

| Old name | Key | Meaning | Read at |
|---|---|---|---|
| `RECOMP_INPUT_TRACE` | `input` | one `[INPUT] ... host port=` line per poll in which a host pad changed, one `[INPUT] rumble` line per change of the motor words, and one `[INPUT] open <path>` line per file the game opens (what a `wait open` can name). The `sources:`, `ports=`, scripted `buttons=` and `script done` lines print without it | `src/pad_input.c:924` |
| (none) | `model_colors` | one `[MODELCOL]` line per `gfx_model_build` call (the census): `spec`/`diff`, the stale words in the two colour locals at entry; `spec_set`/`diff_set`, 1 when a command of the stream loaded it; in NTSC also `model` (`gfx_model_index`), the batches it built and `b100`, how many of them got a nonzero specular (flag 0x100), and `verts`/`vspec`/`vdiff`, the vertices it wrote and how many carry the stale specular and diffuse word. `arg` and `stream` name the model | `src/model_colors_mod.c:246` |

## Debug

| Key | Meaning | Read at |
|---|---|---|
| `model_colors_observe` | `=1`: the `model_colors` mod keeps the stale specular (its hook stays, the slot is not zeroed), so a `model_colors` census sees the original's stack and batches; the `mods=` line then lists `model_colors`, so such a run is never taken as a golden | `src/model_colors_mod.c:248` |
| `pad_peek` | `=va:n[:x],...`: guest dwords (float, or hex with `:x`) printed on every scripted pad poll; up to 8 ranges of 32 dwords | `src/pad_input.c:1060` |

Two toolkit debug keys (documented in the toolkit table) were made for
this game's stage 2 snow: `RECOMP_DEBUG=pb_merge=0` draws every
guest batch on its own, without merging back-to-back triangle batches into
one backend draw (the A/B arm for the snow's frame rate), and
`RECOMP_DEBUG=pb_mlog=N` prints every method of flip N as `[MLOG]` lines,
which showed the snow's strips follow each other with no method between.

The toolkit's `RECOMP_PAD_PRESS` and `RECOMP_DEBUG=pad_script=` (the older
`RECOMP_PAD_SCRIPT` spelling still works, with a deprecation line) press on
top of the game's layer, in the toolkit's USB pad model.
