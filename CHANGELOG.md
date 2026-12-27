# Changelog

What changed for players in each release of the BLiNX: the time sweeper
static recompilation, newest first, in the style of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases are
tagged `vYEAR.MONTH.N`, with `-rc.N` for release candidates, and each
release's section (`## [YEAR.MONTH.N] - YYYY-MM-DD`, the tag without its
v) is its notes on the
[releases page](https://github.com/apexJCL/blinx1-recomp/releases);
.github/workflows/release-wizard.yml stops when the tag has none.
No release contains game data: you build the game from your own disc.

## [Unreleased]

## [2026.12.8] - 2026-12-27

**No more giant see-through planes and white bands at high render
scales, and smoother edges above your screen's resolution.**

- **High render scales without flashing planes:** at 4x to 6x, huge
  translucent planes and white bands flashed across stage 4-2 and the
  ice stages for a frame. The game hides objects on the previous frame's
  visibility results, and above 1x those arrived late, so the port had
  to guess, and a wrong guess drew a hidden object. The wait for them
  now grows with the render scale: a 4-minute run at 6x went from 720
  wrong guesses to none, and 2x to 3x keep their frame rate on the Deck
  and the Mac.
  Thanks for the report.
- **Sharper above your screen's resolution:** a render scale larger than
  the screen (4x and up on a 1440p monitor) used to sample the frame once
  a pixel, so every scale past the screen's size showed the same jaggies,
  only slower. The frame is now averaged down on Windows, macOS and Linux,
  so the extra scale smooths the edges.

### For developers

- **Pins:** xboxrecomp-cli v0.31.0 and toolkit blinx2-v0.18.2, up from
  v0.30.0 and blinx2-v0.18.1 (2026.12.7). gen/ regenerates on the next
  build (the middleware names below).
- **Names:** BLiNX 1's CRI blocks (ADX audio, Sofdec movies) are marked
  as third-party with `[[pipeline.middleware]]`: unnamed functions there
  read `cri_XXXXXXXX` in gen, CRI's own spellings stay bare and names of
  mine there carry `cri_`. 118 new hand names, derived rows 430 -> 669;
  2,957 functions named (was 2,600), 1,746 marked as CRI. gen changes in
  names only.
- **Toolkit blinx2-v0.18.2:** netplay LAN discovery and the session mod
  hold-off; time-stretched session audio (WSOLA, bit-exact at tempo 1);
  occlusion counts at guest resolution above 1x (`occ_grid`); the
  occlusion settle budget follows `render.scale` (8 ms a 1x step, at most
  32 ms); the present averages a shrunk frame (D3D11, Metal); `det.pipe`
  and deterministic scheduling (direct wakes, one APU grant a step, the
  deterministic threads on one CPU on Linux and Windows); Android asks
  for a 60 Hz display mode and caps `render.scale` by memory.
- **CLI v0.31.0:** `[[pipeline.middleware]]`, third-party ranges whose
  functions read as the library's in gen; the new-game
  `config.default.toml` carries `det.pipe`.

## [2026.12.7] - 2026-12-25

**The ice stages stop flickering on Windows and the Steam Deck.**

- **Ice stages without flicker:** on Windows and the Steam Deck, the ice
  stages drew flat slabs across the screen for a frame now and then. The
  D3D11 renderer handed a big skinned batch a half-written vertex buffer
  when its ring wrapped; a batch now always gets one unbroken piece.
  Thanks for the report.

### For developers

- **Pins:** xboxrecomp-cli v0.30.0 and toolkit blinx2-v0.18.1, up from
  v0.29.0 and blinx2-v0.18.0 (2026.12.6). gen/ regenerates on the next
  build: the analysis no longer lifts switch-table runs as code (3 such
  starts in this game; no real function changes).
- **Names:** 430 derived names (`config/symbols.derived.toml`, from
  `xbr derive` with BLiNX 2 as its peer) and 19 hand names for the game's
  own code, and XDK library names from the XDK's `.lib` files and
  XbSymbolDatabase; the symbol map's names now reach gen. gen changes in
  names only.
- **Toolkit blinx2-v0.18.1:** the D3D11 vertex ring never wraps inside a
  batch (one map per batch for all its streams and indices, grown for a
  batch larger than the ring; Metal waits for its last command buffer
  before resetting its rings; `RECOMP_PB_RING_STRESS=N` forces wraps);
  switch-table runs and `not_function` seeds stay out of the function
  list; `div`/`idiv` are defined for a zero divisor and `INT_MIN / -1`;
  `tools/translation_coverage` and `tools/ghidra_naming`; mod API v18.
- **CLI v0.30.0:** `derive` (tiered names from the names a game already
  has, and from a peer game of the same engine), `xdklib` and `xbsdb`
  (XDK library names), `gen_diff` (a regeneration changed names only)
  and `cross_match`; `[pipeline] names` may be the symbol map itself.

## [2026.12.6] - 2026-12-24

**The toolkit merges upstream xboxrecomp v0.19.0: a touch layout editor on
Android, saves from ordinary zips, and Windows and macOS wizard fixes.**

- **Your console saves import from an ordinary zip:** the menu's saves
  import refused zips made with Windows' or macOS' own "Compress", since
  those compress their files. It now reads them, with the same size and
  integrity checks as before.
- **Arrange your own touch controls:** on Android, the menu now has a
  layout editor. Move, resize, add and remove the on-screen buttons, save
  layouts and pick the one you play with, with no file editing.
- **Windows builds get past certificate errors:** when setup's download
  failed Python's certificate check (an expired cross-signed certificate,
  or antivirus HTTPS scanning) the build stopped at NSIS or llvm-mingw.
  It now retries through Windows' own downloader, and every file is still
  checked against its pinned sha256.
- **The macOS wizard finds Homebrew when opened from Finder:** it read
  sdl3, openssl and libepoxy as missing even when they were installed, so
  macOS stayed greyed out. It now finds Homebrew, and runs one install at
  a time.

### For developers

- **Pins:** xboxrecomp-cli v0.29.0 and toolkit blinx2-v0.18.0, up from
  v0.28.0 and blinx2-v0.17.5 (2026.12.5). gen/ regenerates on the next
  build: upstream's narrow `div`/`idiv` replace this fork's lift (same
  code, other text), and every build now compiles with
  `-ffp-contract=off`.
- **Toolkit blinx2-v0.18.0:** upstream xboxrecomp v0.19.0 merged (where
  both sides fixed the same thing, upstream's fix is taken; this fork
  keeps its own pushbuffer executor); cross-host determinism for online
  co-op (vendored musl x87 transcendentals, exact `rcpss`/`rsqrtss`, x86
  default NaNs on arm64, occlusion results always waited for in the
  deterministic mode, `tools/det/compare.py`); wheel force feedback with
  a Wheel page and mod API v17; the touch layout editor
  (`touch.active_layout`); deflated entries in the saves import;
  `ARRAY_ELEMENT16` index runs in the walker (about 14% less walker time
  in heavy scenes); and the `rol`/`ror` by `cl` carry fix.
- **CLI v0.29.0:** `det replay` and `det compare`, the cross-host
  determinism gate for online co-op; `report` reads deflated save zips;
  Windows downloads retry a failed certificate check through
  `curl.exe` (Schannel); the macOS wizard finds Homebrew from a Finder
  launch.
- I took upstream's fixes wherever both sides had fixed the same bug, and
  left upstream's software rasteriser and fixed-function work out: they
  are written for upstream's own pushbuffer executor, which this fork
  does not use.

## [2026.12.5] - 2026-12-09

**The Round 1 boss is random again, wheels and joysticks, and a smoother
game on Android phones.**

- **Round 1 boss:** the Dust Keeper now picks which way to hop at
  random, as on the console, so it starts its attack from a different
  spot from one fight to the next. Before, it hopped the same way every
  time. The fix is in the recompiler, so the game regenerates with it
  when it builds.
- **Wheels and joysticks:** a wheel, pedal set or flight stick that is
  not a gamepad can now drive the game. On the menu's "Wheels and
  joysticks" page, turn the wheel or press a pedal to bind it, then set
  its range, dead zone and direction. On macOS, Linux (the Steam Deck
  included) and Android for now; Windows comes later. A device you never
  bind is left alone.
- **Render scale past 4x:** the menu's Render scale is no longer capped
  at 4x; the factor is yours to pick. Only your GPU's limits lower it
  (its largest texture size), and each step costs more video memory and
  speed.
- **Smoother on Android:** shaders are prepared ahead from a list the
  game keeps, so a stage you have visited before loads without hitches;
  frames reach the screen without a copy; the touch controls no longer
  cost frames while you steer; and the APK is a release build, so the
  app's Java side runs compiled.
- **Android builds made on Windows:** the APK left out its bundled
  defaults, so it had no Start page, no menu and the stock touch layout.
  It now has them.
- **The wizard builds on exFAT and FAT32 drives:** a build folder on
  such a drive (a USB stick or an SD card, say) made the wizard stop and
  say the release had moved. It now builds there.
- **Closer to the console:** when the game tests for zero right after
  two code paths meet, the recompiler now reads the result instead of a
  register the game has just overwritten, so the choices made that way
  come out as on the Xbox. It also locks `xchg` on memory as the console
  does, leaves the flags alone after a shift by zero, and fills memory
  in checked blocks. The game regenerates with these fixes when it
  builds.

### For developers

- **Pins:** xboxrecomp-cli v0.28.0 and toolkit blinx2-v0.17.5, up from
  v0.27.0 and blinx2-v0.17.4 (2026.12.4). The lifter changes the
  generated code (46 sites, 9 of them decided differently), so gen/
  regenerates on the next build.
- **Toolkit blinx2-v0.17.5:** the lifter fixes (the zero-flag join,
  atomic `xchg` on memory, shifts by `cl` at a zero count, single reads
  for memory read-modify-write and `div`), wheels and joysticks on the
  SDL hosts (`input.joysticks`), tilt steering for games that opt in
  (mod API v15), hidden mods (mod API v16), one wake per guest CPU
  hand-off, and for the GLES backend shader warm-up, shared occlusion
  fences, ranged draws, a zero-copy present on Android and the opt-in
  ASTC stock-texture cache (`textures.stock`); and `render.scale` with
  no fixed top (only the GPU's limits lower it).
- **CLI v0.28.0:** drop-in mod packages (`mods`), `enhance textures
  stock` (the ASTC cache for phones), release APKs by default (`build
  android --debuggable` on request), exact 0 and 255 alpha after the
  upscale, the wizard's headless `--prepare` and `--play` for
  RecompLauncher, and the wizard on drives that record no owner.
- `[pipeline] adx_notice = false`: `analyze` prints only the one-line
  CRI ADX finding, since this game's guest threading is settled.

## [2026.12.4] - 2026-12-04

**BLiNX on your own Android phone or tablet, built from your own copy of
the game on a Windows PC, Mac or Linux PC.**

- **Android, early:** the wizard has a new "Android phone or tablet"
  card. Tick the Android SDK licence on Review, build, then plug the
  phone in and tap "Look for my phone" and "Install and copy the game".
  The app draws with OpenGL ES 3 on phones that have it (the test phone
  runs the game at its full 30 frames a second) and with the much slower
  CPU renderer on the rest. A controller is best; on-screen touch
  controls show while no controller is connected and no keyboard is in
  use, hide the moment a pad connects and come back when it disconnects.
  Back opens the game menu. Texture packs do not apply on the phone yet.
  The first launch opens a Start page with the common settings. Needs an
  arm64 device on Android 11 or later. There is no APK to download, and
  there never will be: each player builds the app from their own dump,
  and it stays on their own devices. The first Android build downloads
  about 2 GB and needs about 6 GB more disk; [docs/android.md](docs/android.md)
  has the steps by hand.
- **Fewer draw calls in busy scenes:** batches of triangles stay merged
  when the game sets the same state again, on every renderer.
- **Texture packs find more textures:** a pack made from the game's files
  now also matches the textures the game rebuilds as it loads them, with no
  texture dump needed.

### For developers

- **A safer memory fill:** a block fill that reached the hardware or
  wrapped past the end of memory now takes a checked path instead of
  stopping the game. Generated code changes, so the next build
  regenerates it.
- **Pins:** xboxrecomp-cli v0.27.0 and toolkit blinx2-v0.17.4, up from
  v0.25.0 and blinx2-v0.17.2. v0.27.0 is the first CLI that knows the
  `android` target, `package android` and the wizard's Android flow.
- **`android` in every target list:** `[build]`, `[package]` and
  `[wizard] targets`. The `[android]` defaults fit (package
  `com.example.blinx1`, label `BLiNX1`), so there is no table. The APK is
  self-built and debug-signed with the builder's own key, and is never
  published or attached to a release.
- **Toolkit blinx2-v0.17.3 and v0.17.4:** the OpenGL ES 3 backend (the
  default on Android), the launch page (`prelaunch.show`, on for Android
  and iOS, off on desktops), the Android APK on Windows and Linux hosts,
  mod API v13 and v14 (BLiNX 1's mods build unchanged, with no mod
  packages), level-0 texture pack matching, and the `rep stos` lifter fix.
- **CLI v0.26.0 and v0.27.0:** `package android`, `setup --android` on
  Windows and Linux, `android devices`, the wizard's `--headless`, the
  per-stage generation key (every build folder regenerates once), and
  `--ccache`.

## [2026.12.3] - 2026-12-03

**A reworked in-game menu, the loading frame over the whole wide screen,
wide screen fixes that follow the aspect ratio, and PAL builds again.**

- **A reworked in-game menu:** sections sit on an icon rail with a help
  pane beside them, and the pad drives it all (LT and RT page between
  sections, the right stick scrolls the help, Start closes). Resetting
  settings on the Files page asks first, and the stock theme is clearer,
  with the Atkinson Hyperlegible face. The Render page's "Menu colours"
  row switches to a theme in the game's own colours; stock stays the
  default.
- **Windows builds get past a broken download mirror:** the wizard's
  setup fetched NSIS from whichever SourceForge mirror it was sent to,
  and one with an expired certificate stopped Windows builds in France.
  It now tries four named mirrors, each checked against the same
  sha256.
- **The loading frame closes over the whole wide screen.** At 16:9 and
  16:10 the metal frame that closes for NOW LOADING, and opens again on
  the title's menus and each stage, covered only the 4:3 middle, so the
  screen behind it showed at the sides. It now spans the whole width, its
  art stretched to fit. The "Wide screen fixes" mod does it ("Loading
  frame at the sides", on by default); nothing changes at 4:3.
- **The PAL disc builds again.** Since the soften filter mod, a PAL
  (version 3) dump stopped at the first build step with "uses names
  release pal-v3 cannot build". The filter now knows where the PAL game
  keeps its full-frame copy, so PAL builds and gets the same "Soften
  filter" setting as NTSC.
- **The wide screen fixes follow the aspect ratio.** The "Wide screen
  fixes" mod is now on whenever the aspect ratio is wider than 4:3 and off
  at 4:3, with nothing to switch: its row on the Mods page shows what the
  aspect decides. A new aspect applies at the next start, and the mod's
  state says so until then. Its three parts (objects, lens flares and the
  loading frame at the sides) can still be turned off one by one.
- **The Mac wizard has a new file name:**
  `blinx1-wizard-<version>-macos-arm64.zip` (it was `-macos.zip`), the
  name game launchers look for. A wizard you already have still finds
  new releases.

### For developers

- **Pins:** xboxrecomp-cli v0.25.0 and toolkit blinx2-v0.17.2, up from
  v0.24.0 and blinx2-v0.17.1.
- **Toolkit blinx2-v0.17.2:** the menu rework (icon rail, help pane,
  pad-first focus, reset dialog, Atkinson Hyperlegible Bold, an opt-in
  game colour theme from `[overlay.theme]`), on-screen touch controls
  for iOS and Android, iPadOS and iPhone builds, `textures.edits` edit
  packs, mod API v12 (entry registers for hooks),
  `XBOX_SET_FOLLOWS_ASPECT`, the HUD table's `[[projection]]` and
  `[[split]]` rows, fixed-function lit colours under vertex programs,
  and a POSIX contiguous-RAM mapping leak fixed.
- **CLI v0.25.0:** launcher listings (`.decompbuddy.json` at every public
  export, `recomplauncher.json` from `[wizard.launcher]`), `enhance
  textures unpack` and `repack`, doctor notes for missing
  `config.default.toml` rows, a WARNING naming unresolved indirect calls
  in golden and bench runs, and goldens must pin the menu and the stats
  overlay off; `setup` falls back to four named SourceForge mirrors when
  the NSIS download fails, `hud-map` knows `[[projection]]` and
  `[[split]]`, and `enhance overlay` makes the menu's game colour
  theme from the owner's dump.

## [2026.12.2] - 2026-12-02

**The 2-2 floater keeps its colours, and the Round 4 (Forgotten City)
shadows stay whole on wide screens.**

- **The 2-2 floater keeps its colours.** The floater on stage 2-2 and the
  spiker it turns into came out washed cyan, from a colour the original
  code never sets (the Xbox happened to leave it near black). It is now
  the "Model colour fix" mod, on by default; no other model was affected.
  The [wiki](https://github.com/apexJCL/blinx1-recomp/wiki/Original-bugs-the-Xbox-hid)
  explains it.
- **Round 4 (Forgotten City) shadows stay whole on wide screens.** At 16:9
  and 16:10 the stage shadows in Round 4 broke into panes that flickered
  as the camera turned. The widescreen view placed parts of each shadow as
  if they were flat screen overlays; they now draw with the rest of the
  scene, as at 4:3 ([#5](https://github.com/apexJCL/blinx1-recomp/issues/5)).

### For developers

- **Pins:** toolkit blinx2-v0.17.1, up from blinx2-v0.17.0; the CLI stays
  at v0.24.0.
- **Toolkit blinx2-v0.17.1:** shadow volumes that count into destination
  alpha skip the Hor+ 2D layer test on both backends, and function
  discovery finds the starts the seed lists carried (22 more functions
  on BLiNX 1's seeded run, none lost); the recompiler removes a stale
  `recomp_stubs_unresolved.c` once nothing is left unresolved.

## [2026.12.1] - 2026-12-02

**Two missed pieces of game code are back: the 2-2 waterfall and the
world 8 boss play as on the console.**

- **The logs on the 2-2 waterfall are back.** Two of the stage's three log
  spawners never ran, so logs only fell at the far end of the stage; now
  they also drop past Blinx by the clock.
- **The level 8 boss gets back up after a takedown and can be beaten.**
  Knocked down with trash, the boss stayed on its back with stars
  forever; now it recovers once the stun ends and the fight goes on.

## [2026.12.0] - 2026-12-01

**BLiNX 1 builds from a clean retail disc too, and the developers' stage
select comes back as a mod.**

- **The retail disc is accepted as it comes.** The original and Platinum
  Hits discs' untouched `default.xbe` (sha256 `6f7dcd70…`) no longer
  warns "modded code": the builder writes the one byte that told it apart
  from the supported rip into its own copy, so it builds exactly the same
  game. Your disc or folder is never changed.
- **The developers' stage select, as a mod (off by default).** The game
  hides a stage select that no menu reaches. Turn on the Stage select mod
  on the menu's Mods page, then pick "Open the stage select" at the
  title's main menu: any of the 40 stages starts from there, and a card at
  the top left names the one under the cursor. The cursor skips over the
  four boss rushes, which hang on the loading screen, and the one empty
  entry.
- **Wide screen fixes on the Mods page.** The Hor+ fixes for objects
  popping in at the old 4:3 edge and lens flares cut there are now the
  "Wide screen fixes" mod, on by default, with a setting for each.

### For developers

- **Pins:** xboxrecomp-cli v0.24.0 and toolkit blinx2-v0.17.0, up from
  v0.23.0 and blinx2-v0.16.0 (2026.11.3).
- **The clean retail XBE needs CLI v0.24.0:** `[[xbe.variant]]` lists it,
  one byte from the supported dump, and the Hor+ fixes' hook slots are
  `name:` entries resolved per release.
- **Toolkit blinx2-v0.17.0:** upstream xboxrecomp v0.18.0 merged (its
  x86-64 MMIO forms, the `+inf` w rule, heap split and 64 KB VA
  alignment by default); mod API v11 (`input_watch`, `placement_delta`,
  `file_watch`); `RECOMP_NT_VA_ALIGN`; Hor+ post passes over the whole
  wide frame; `RECOMP_TRACE=skip`; `prof_buckets.py --top`.

## [2026.11.3] - 2026-11-27

**Native Linux and the Steam Deck without Proton, a vsync switch and a
volume knob in the menu, and faster frames on the Deck.**
BLiNX 1 also gets a sharper picture above 1x.

- **Sharper picture above 1x, on by default.** The game blends every
  frame with a copy one pixel to the left. When the game is upscaled, that
  copy lands 2 or more pixels away and smears the picture. The new Soften
  filter mod keeps the blend one screen pixel wide ("fine", the default),
  so 1x looks exactly as before. Set it to "on" for the game's look at
  every scale, or "off" for no blend at all, on the menu's Mods page.
- **Full diagonal speed on round pads, on by default.** A full diagonal on
  the left stick now runs 1.69x as fast as straight, as on the keyboard.
  Turn it off with Controls > Sticks > Square left stick, or cap all
  diagonals at straight speed with the Clamp diagonal speed mod.
- **Clamp diagonal speed (optional).** A new mod on the menu's Mods page,
  off by default: caps diagonal speed at straight speed, as in BLiNX 2.
  Without it, full diagonals on the keyboard and with Square left stick
  run 1.69x as fast as straight. Side effect: a diagonal tap no longer
  counts as a stick shake.
- **Speed readout (optional, debug).** A new mod on the Mods page, off by
  default: shows Blinx's run speed in the top-left corner. 1.00 is a full
  straight push; a full diagonal on the keyboard or with Square left stick
  reaches 1.69. The card shows only while the menu is enabled (the
  default).
- **Texture packs** get the BLiNX 2 treatment, and the draw-distance help
  now notes its frame cost.
- **Smoother stage 1-3 on the Steam Deck:** 30 fps at stock, up from
  27.6-29.5, and 25.9 fps enhanced, up from 20.8, with the run-ahead
  walker. Lens flares no longer draw through walls on D3D11.
- **Native Linux.** The game now has a native Linux build of its
  Direct3D 11 renderer (dxvk-native), so SteamOS no longer needs Proton.
  `install.sh` copies an existing Proton install's saves and settings
  over. A game started on a Steam Deck outside Steam warns that Game Mode
  controls need Steam.
- **Vsync on the menu** (`present.vsync`). Stock stays the default.
- **Master volume** (`audio.volume`) on a new Audio page in the menu.
- **The same menu everywhere:** holding Back+L3 opens the menu and F3
  shows the stats strip, as in every game. The menu is drawn at the
  display's native resolution, so it stays sharp at any render scale.
- **Texture packs:** pick a pack by name on the Pack page. Pack v5
  recolours palettised textures from the live palette, and pack v6 gives
  shrunk text and 2D art mip chains, so text at 2x and 3x is no longer
  doubled or stair-stepped.
- **Faster frames:** the GPU command walker now runs ahead of the game
  by default, the occlusion wait happens on the GPU instead of a spin,
  draws merge across more state changes, and stdio is buffered on
  Windows.
- **Fixes:**
  - Textures that use signed channels now filter correctly on D3D11 and
    Metal.
  - A pad button held while the game boots no longer fires on the first
    frame.
  - The recompiler no longer reads unset CPU flags where code paths join.
- **Crash reports:** a `[FATAL]` line on every host when startup config
  fails.

### For developers

- **Pins:** xboxrecomp-cli v0.23.0 and toolkit blinx2-v0.16.0, up from
  v0.21.0 and blinx2-v0.14.0 (2026.11.2).
- **Present shaders come from the toolkit:** librashader and the
  `shaders/` presets are staged beside every exe that links the
  enhancements layer, so the game's own `xboxrecomp_present_shaders` call
  is gone.
- **Names reach recomp:** the toolkit's `recomp --names` resolves the
  manual file's hand-written addresses through `[pipeline] names`, so a
  build from the public pins no longer stops at recomp.
- The crash handler runs the on-death hooks.
- **Toolkit blinx2-v0.16.0:** the dxvk-native D3D11 backend for Linux
  and librashader's D3D11 runtime there; the occlusion settle on the GPU;
  the checkpoint and semaphore defers, on by default; walker decode trims;
  `d3d11_prof` GPU timestamps and `host_prof`; PNG frame dumps on writer
  threads; `recomp --trace-stores`; `RECOMP_TRACE=suspend`; flags assigned
  at joins the recompiler cannot follow; the NOTICE's LGPL list and the
  patched librashader.so.
- **CLI v0.23.0:** `package` for native Linux, with the migration from a
  Proton install; `.recomp.json` for recomp.fyi; `doctor` warns on menu
  drift; `disc run` and `disc list`; `bench golden` ships hdd seeds and
  pad files to native Windows hosts; the build wizard's redesign (welcome,
  update path, help report); `enhance` packs v4 to v6 (recolour, mips,
  detile, dering, tone flattening); `report` replays menu bug reports; a
  disk-floor guard.

## [2026.11.2] - 2026-11-04

**The menu is readable on the Deck, and another release of the disc
gets a clear warning.**

- **A menu sized for your screen.** On the Steam Deck the menu is now
  large enough to read, and on a high-DPI desktop it follows your scale.
  Render scale and shaders no longer change its size, the Size setting
  applies at once, and taps reach every button at render scale 2 and 3.
- **A clear warning for another release.** A dump other than the one
  this port was made from (another region or revision) now gets a
  warning, and the wizard asks before building it, instead of a build
  that fails at the very end with `undefined symbol: sub_0009AD80_gen`
  and no reason. The port is made from the NTSC-U, version 6 dump.

### For developers

- **Pins:** xboxrecomp-cli v0.21.0 and toolkit blinx2-v0.14.0, up from
  v0.20.0 and blinx2-v0.13.0. The `[xbe] region`, `version` and
  `title` keys, which v0.20.0 refused, name the reference release.
- **`.gitattributes`:** JSON stays LF on Windows checkouts.
- **New in the CLI:** `saves list` and `saves import`, `[system]
  languages` for the toolkit's `system.language`, and the release gate
  (`[xbe] region`, `version`, `title`).
- **New in the toolkit:** mod API 8 (a 3D debug draw at the flip),
  `RECOMP_DEBUG=tex_dump=<dir>` for texture packs, and groundwork for an
  in-window game reset, off by default.

## [2026.11.1] - 2026-11-03

**The Windows build wizard works again, and your saves can travel.**
2026.11.0's wizard could stop partway on Windows; this patch fixes it
and brings a mouse-friendly menu along.

- **Windows wizard fixed.** Builds on a Windows PC with Git's default
  settings finish again: the toolkit's shader files stay LF, so the
  package step no longer refuses `shaders/param-kinds.toml`, text is
  written as UTF-8 whatever the system code page, and Retry works after
  a failed step.
- **Move your saves.** The menu's new Saves page exports your saves to a
  zip and imports one on another PC. Your current saves are backed up
  first, and the game closes so its next start loads the imported ones.
- **Share your settings.** The Files page exports your settings or a
  shader profile and imports one back, with a file browser in the menu.
- **The menu takes the mouse.** Hover, click, drag sliders and scroll;
  an on-screen keyboard pops up for renames on a touch screen.
- **A tidier menu.** Compact and expanded sizes (R3), a toolbar that
  folds to icons and button glyphs in the footer.

### For developers

- **Pins:** xboxrecomp-cli v0.20.0 and toolkit blinx2-v0.13.0, up from
  v0.19.0 and blinx2-v0.12.0, the same as BLiNX 2's 2026.11.1. The CLI
  writes every text file as UTF-8, clones the toolkit with
  `core.autocrlf=false` and heals an older CRLF clone; the toolkit's
  `.gitattributes` keeps packaged text LF. The bootstrap `blinx1.py` is the
  CLI's refreshed template.
- **Why a patch release:** the fix lives in the CLI and the toolkit, and
  the wizard runs the pinned CLI, so the pins had to move before players
  could build again. The toolkit's menu changes come along.
- **Mod API 7** (`glyph_name`, the `{ctl:}` token, a per-mod status
  panel) and **deterministic mode** (`RECOMP_DEBUG=deterministic`, off: a
  virtual clock, a fixed thread order and OHCI pads on that clock, so a
  pad replay repeats on one host) are in the toolkit; stock runs read
  the clock as before.

## [2026.11.0] - 2026-11-01

**Real console sound, cleaner CRT shaders and a friendlier menu.**

- **The real audio DSP, on by default.** The game's own sound programs now
  run on the emulated Xbox audio DSP (reverb, effect sends, the game's own
  mix) instead of a plain stereo fold. `RECOMP_APU_DSP=0` in
  `config/launch.env` brings the old sound back.
- **CRT shaders fixed at high scales.** The shader picture sits in the
  game's frame, and the scanlines no longer band at render scale 2 or 3.
- **Shader profiles.** Chain up to 8 shaders, tune them, save them by
  name on the Shaders page and switch between them. On/off effects are
  toggles now, not sliders.
- **A friendlier menu.** Changed rows are marked, Save and Revert work
  from any page, leaving with unsaved changes asks first, and the
  selected row explains itself in the footer.
- **Widescreen, one step closer.** With a wide `display.aspect` the seam
  at the old 4:3 edge is gone and the camera's lens flare reaches across
  the whole screen. The default stays 4:3 until wider ratios are checked
  through the game.

### For developers

- **Pins:** xboxrecomp-cli v0.19.0 and toolkit blinx2-v0.12.0, up from
  v0.16.0 and blinx2-v0.9.0, the same as BLiNX 2's release.
- **Hor+ fixes:** the toolkit no longer takes a post pass that reads the
  padded frame for a movie and puts it back at 4:3 (the seam), and the
  game's lens-flare wrapper draws over the side bands.
- **Lifter:** the toolkit lifts the 8- and 16-bit one-operand `mul`,
  `imul`, `div` and `idiv` as the CPU runs them. 21 sites in gen change;
  in one, a function was handed a float that the old lift had turned
  into 0 or NaN.
- **Why the DSP is on:** it is the faithful path; the stub skipped the
  game's effects mix. The default now lives in the toolkit for every
  game.
- **The RAM cache is now the toolkit's default for every game.**
  BLiNX 1 keeps `ram_cache = true` in its `config.default.toml`; nothing
  changes for players.
- **Per-title hard disk:** dev runs without `RECOMP_HDD_DIR` now use
  `<data>/xboxrecomp/<title id>`, copying old saves once from the shared
  root. Installed builds are unchanged.
- **Extraction:** `blinx1 extract` writes the owner's stages to a local
  Godot project from the `[extract]` table in `game.toml`; nothing it
  writes is shared.

## [2026.10.0] - 2026-10-29

**BLiNX: the time sweeper, on your PC, Steam Deck and Mac.** The first
release: the build wizard turns your own disc image into a native game for
Windows, macOS and Linux (Steam Deck included). Early days: the logos, the
title and the attract demo run on macOS and the Steam Deck, and play past
the title is not fully checked yet, so expect crashes and report them.

- **The build wizard.** Download `blinx1-wizard-*` for your system, point
  it at your disc image, and it builds and installs the game.
- **CRT looks.** Shadow mask, scanlines and a gentle curve on the final
  picture: `crt-lottes`, `crt-lottes-fast`, `crt-hyllian`, or AMD's `fsr`
  upscaler. Metal and Direct3D 11, with nothing extra to install on
  Windows.
- **A Shaders page.** Pick a shader in the menu and tune its curvature,
  mask, scanlines and bloom live, with a Reset to preset. The page shows
  only where this system can run the shaders.
- **An in-game menu, on by default.** F10, Guide+A or Back+L3 held for a
  moment (and an Elite's P1 on macOS) opens it over the game: change the
  options while you play, rebind the host actions, turn mods on or off.
  Save keeps only what you changed. On a Steam Deck, SteamOS keeps
  Guide+A: use Back+L3, or bind R4 to F10 once in Steam Input (Back Grip
  Buttons > R4 > Keyboard > F10).
- **A stats strip.** F3 shows fps, frame time, pacing, scale and backend
  in the corner.
- **Sharper pictures.** Render scale up to 4x, anisotropic filtering, the
  present filter and fullscreen, in `config.toml` or the menu. The game
  draws as stock until you set one.
- **Draw distance mod.** On the Mods page: distant objects stay on screen
  up to 4 times further, so less pops in at high render scales.
- **Less disk wear.** The game's cache partition lives in memory (up to
  750 MB of RAM) instead of rewriting about 7 GB an hour on your disk.
- **Fast snow stages.** The snow, thousands of tiny draws a frame, now
  costs a fraction of the frame.
- **Controllers.** Hot-plug and rumble through the game's own USB pad path,
  and an 8BitDo pad over Bluetooth on the Mac no longer drops input while
  it vibrates.
- **Fixed:** movies and the attract demo run at full speed; the game no
  longer freezes with the sound stuck after a few minutes, runs out of
  memory loading its first stage, or hangs at boot waiting for the GPU.

### For developers

- **Pins:** xboxrecomp-cli v0.16.0 and toolkit blinx2-v0.9.0, the same as
  BLiNX 2's release. The game builds with `-DXBOXRECOMP_ENHANCE=ON`, so the
  menu, the options above and the mods are in every build.
- **Version scheme:** releases are dated (`vYEAR.MONTH.N`), as in
  BLiNX 2. A first release is not a promise of stability; reports from
  players decide what comes next.
- **Why the RAM cache is on for BLiNX 1:** the game rewrites its cache
  partition all the time. On the same route, a Mac run wrote 0.3 MB with
  it on and 284 MB with it off, for about 565 MiB more RAM. The toolkit's
  default stays off, and so do the other games for now; `ram_cache =
  false` under `[storage]` brings the disk back.
- **Why the menu is on by default:** closed, it draws nothing and takes
  no input but the Guide+A and Back+L3 chords, and players should find F10
  without editing a file. `enabled = false` under `[menu]` turns it off.
- **Shaders:** `present.shader` (`RECOMP_PRESENT_SHADER`, default `none`)
  runs a RetroArch slang preset through librashader v0.12.0, fetched at
  build time, pinned by sha256 and loaded at run time: without it the game
  logs one line and looks stock. On x86-64 Windows it is the toolkit's
  own D3D11-only build, which imports only system DLLs, so it needs no
  D3DX9 or Visual C++ runtime. Overrides live in
  `[present.shader_params.<preset>]`; my wrapper presets calm the
  upstream curvature.
- **Licences:** every package carries the full third-party notices. The
  Windows exe's MinGW-w64 and llvm-mingw runtime terms are in `LICENSES/`
  with a `NOTICE` naming what each one links; the macOS app ships each
  bundled dylib's licence in `Resources/LICENSES` with
  `BUNDLED-LIBRARIES.md`; librashader's MPL-2.0 text and crate notices sit
  in `shaders/`.
- **Game defaults that differ from the toolkit**, each for a measured
  reason (`docs/env.md`, `src/main.c`):
  - `RECOMP_VBLANK=paced`: the plain tick ran at about 43 Hz on the Mac,
    so movies and gameplay were slow. Paced gives 60 Hz, as in BLiNX 2.
  - `RECOMP_DISPATCH_GATE=1`: the game's DirectSound guards its voice
    lists only by raising IRQL, so a game thread and the sound DPC could
    edit one list at once and spin forever. The gate takes one lock on
    every raise to DISPATCH. A route that froze at vblank 5400 without it
    ran to 12000 with no underrun.
  - XBE section paging: with every section loaded at boot, 64 MB left too
    little heap for the first stage. Non-preload sections now load on
    `XeLoadSection`, as on the console.
- **Under the hood:** the pads come through the toolkit's USB pad source
  (the game reads them through the OHCI controller), with BLiNX 2's pad
  layer on top; the PGRAPH fence follows the XDK 5558 layout; the snow
  fix merges back-to-back triangle batches with the same draw state into
  one draw.
- **Not yet:** widescreen. A Hor+ cull fix is in, but `display.aspect`
  stays 4:3 until wider ratios are checked on BLiNX 1.
- **Native Windows is tested:** the wizard's fresh and patch builds passed
  on a stock Windows 11 PC.

[Unreleased]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.8...HEAD
[2026.12.8]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.7...v2026.12.8
[2026.12.7]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.6...v2026.12.7
[2026.12.6]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.5...v2026.12.6
[2026.12.5]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.4...v2026.12.5
[2026.12.4]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.3...v2026.12.4
[2026.12.3]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.2...v2026.12.3
[2026.12.2]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.1...v2026.12.2
[2026.12.1]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.12.0...v2026.12.1
[2026.12.0]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.11.3...v2026.12.0
[2026.11.3]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.11.2...v2026.11.3
[2026.11.2]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.11.1...v2026.11.2
[2026.11.1]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.11.0...v2026.11.1
[2026.11.0]: https://github.com/apexJCL/blinx1-recomp/compare/v2026.10.0...v2026.11.0
[2026.10.0]: https://github.com/apexJCL/blinx1-recomp/releases/tag/v2026.10.0
