# BLiNX: the time sweeper

<!-- xbr:badges -->
[![Release](https://img.shields.io/github/v/release/apexJCL/blinx1-recomp)](https://github.com/apexJCL/blinx1-recomp/releases/latest) ![Windows](https://img.shields.io/badge/Windows-x64-0078D6) ![macOS](https://img.shields.io/badge/macOS-Apple%20silicon-000000?logo=apple) ![Linux](https://img.shields.io/badge/Linux-testing-FCC624?logo=linux&logoColor=black) ![Steam Deck](https://img.shields.io/badge/Steam%20Deck-Proton-1A9FFF?logo=steamdeck) ![Android](https://img.shields.io/badge/Android-arm64-3DDC84?logo=android&logoColor=white)
<!-- /xbr:badges -->

![Blinx stops time with the Pause power in the attract demo](docs/images/hero.png)

A static recompilation of the 2002 Xbox game, where a cat with a vacuum
cleaner stops, slows, rewinds and records time. Its code is recompiled into
a program, built from your own disc, that runs natively on Windows, Apple
silicon Macs and Android phones (early), and through Proton on a Steam Deck or
Linux PC (a native Linux build is in testing): the whole game plays
through, sharper, wider and with mods the Xbox never had.

## Highlights

- **The whole game plays through:** several players have finished it on
  this port, with sound and saves; the 2-2 waterfall logs and the world 8
  boss play as on the console.
- **The developers' stage select, restored:** a hidden stage select no menu
  reaches, back as a mod; start any stage from the title's main menu.
- **Bugs the Xbox hid, fixed:** the 2-2 floater keeps its colours with the
  Model colour fix, on by default
  ([the wiki](https://github.com/apexJCL/blinx1-recomp/wiki/Original-bugs-the-Xbox-hid)
  explains it).
- **A sharp picture above 1x:** the game blends every frame with a copy one
  pixel to the left; the Soften filter keeps that blend one screen pixel
  wide, so upscaled frames don't smear.
- **Full diagonal speed on today's pads:** Square left stick gives a round
  stick the original pad's square gate, so diagonals run as on the Xbox;
  Clamp diagonal speed caps them as BLiNX 2 does.
- **Render scale with no fixed top:** the 3D at 2560x1920 at 4x, and
  higher where your GPU allows, instead of 640x480
  ([pictures](#render-scale)).
- **Widescreen (Hor+), optional:** 16:9, 16:10 or 21:9 show more of the
  stage at the sides, with fixes for culling, lens flares and the loading
  frame; not checked through the whole game, so 4:3 stays the default
  ([pictures](#aspect-ratio)).
- **Draw distance:** objects stay on screen up to 4 times further, so less
  pops in at high render scales.
- **CRT shaders and FSR:** crt-lottes, crt-hyllian or AMD's fsr upscaler,
  tuned live and saved as your own profiles ([pictures](#profile)).
- **Filtering:** anisotropic filtering up to 16x, and nearest, linear or
  integer scaling to the window ([pictures](#anisotropic-filtering)).
- **Texture packs you make yourself:** upscale the game's textures from
  your own files and pick the pack in the menu
  ([how](docs/playing.md#texture-pack)).
- **The real Xbox sound:** the game's own sound programs run on the
  emulated audio DSP, with its reverb and effects mix.
- **An in-game menu:** F10, or Back+L3 on a pad, opens it over the running
  game: render options, shaders, texture packs, volume, vsync, mods,
  controls and saves ([picture](#the-in-game-menu)).
- **Gamepads:** hot-plug and rumble, with Steam Deck controls in Game Mode
  and touch controls on Android.
- **Saves that travel:** export your saves to a zip on the menu's Saves
  page and import them on another machine.
- **Easy on your SSD:** the game's cache partition lives in memory instead
  of rewriting about 7 GB an hour on your disk.

## Get started

You need your own copy of the game: there is no game data or game code in
this repository or its releases.

<!-- xbr:readme:download -->
> [!TIP]
> **Get the builder:** download the wizard for your computer from the
> [latest release](https://github.com/apexJCL/blinx1-recomp/releases/latest),
> point it at your own disc image, and it builds and installs the game for you.
>
> | Your computer | Download |
> |---|---|
> | Windows 10 or 11 (x86-64) | `blinx1-wizard-<version>-windows-x64.zip` |
> | Mac (Apple silicon) | `blinx1-wizard-<version>-macos-arm64.zip` |
> | Steam Deck or Linux PC | `blinx1-wizard-<version>-linux-x64.tar.gz` |
<!-- /xbr:readme:download -->

<!-- xbr:readme:release -->
> [!IMPORTANT]
> **Supported game version.** This port is built for one release of
> BLiNX: the time sweeper only:
>
> | | |
> |---|---|
> | Title | BLiNX: the time sweeper |
> | Title ID | `0x4D530013` |
> | Region | NTSC-U |
> | Version | 6 |
> | `default.xbe` sha256 | `771b8b6347d6f4348b79911210c1e17f7a1cd1fbfd3356d56bebee74f04bf745` |
> | or, the retail disc as it comes | `6f7dcd702f1f72c608c6117c2cdea49457dfae25e6b5aa258bd24e7a38259ec7` |
>
> The second is the untouched XBE of the original and Platinum Hits discs.
> The first is the same file with a one-byte disc-check patch that some
> rips carry; the builder writes that byte into its own copy of a retail
> XBE, so both build the same game.
>
> The wizard checks your copy on its Dump page before it builds; by hand,
> `./blinx1 fingerprint /path/to/your/disc.iso` says the same. Another
> region or version is **not supported**: it warns "another release", and
> the game may crash or misbehave. A modded copy warns too.
<!-- /xbr:readme:release -->

## How the builder works

<!-- xbr:readme:wizard -->
- Checks your computer and fetches the build tools it needs, each download
  checked against a known checksum. It sends nothing of yours.
- Checks your disc image or game folder, and says before building when it
  is another release or a modded copy.
- Builds an installer for this computer, or for another one: a Windows setup
  program, a Mac app (`.dmg`), a Steam Deck bundle that adds the game to
  Steam, or an Android app that it installs on your phone over USB.
- Lets you pick the basic options before building:
  - Render scale
  - Start fullscreen
- Makes small updates for a device that already has a build, and reuses
  most of the work when you build again.
<!-- /xbr:readme:wizard -->

Step by step, with the SmartScreen and Gatekeeper prompts, and the by-hand
route: [docs/playing.md](docs/playing.md#build-the-game).

## Status

**Fully playable**, at 4:3 as on the Xbox. Release 2026.12.1 fixed the
last two bugs that held the game back: the falling logs on the 2-2
waterfall, and the world 8 boss, which now gets back up after a takedown
and can be beaten. Hit something wrong? [Report it](#report-a-bug).

| You play on | Graphics | State |
|---|---|---|
| Windows 10 or 11 | Direct3D 11 | Fully playable. |
| Steam Deck, Linux (Proton) | Direct3D 11 (DXVK) | Fully playable. |
| Mac (Apple silicon) | Metal | Fully playable; the screenshots here were taken on it. |
| Steam Deck, Linux (native, testing) | Direct3D 11 (DXVK-native, Vulkan) | Testing: built with `blinx1 package linux`, not in the wizard yet; details in [docs/playing.md](docs/playing.md#platforms). |

Known issues (all of them: [docs/playing.md](docs/playing.md#known-issues)):

- Widescreen is in, but not checked through the whole game, so the
  default stays 4:3.

**iPad and iPhone (testing).** You can also build the game for your own
iPad or iPhone on your own Mac with Xcode, sign it with your own Apple
account, and play it with a game controller. It is self-build only: no
App Store, TestFlight or app file from this project, and the build never
leaves your devices.
[docs/ipad.md](docs/ipad.md) has the steps.

**Android (early).** The same self-build route works for an arm64 Android
11+ phone or tablet, from your Windows PC, Mac or Linux PC: pick "Android
phone or tablet" in the wizard. It draws with OpenGL ES 3 where the device
has it, else with the much slower CPU renderer. There is no APK to
download: you build it from your own copy of the game.
[docs/android.md](docs/android.md) has the steps.

## Saves

Where the saves live, with and without the launcher, and how two games can
share them: [docs/playing.md](docs/playing.md#saves).

## Features in detail

![The title screen](docs/images/title.png)

![Blinx in a lamplit stage of the attract demo](docs/images/stage.png)

### The in-game menu

F10 on the keyboard (Guide+A, or Back+L3 held on a pad) opens a menu over
the game while it keeps running. Its pages: Render (scale, aspect,
filtering), Shaders, Pack (texture packs), Audio (the master volume), Mods,
Stats, Controls, Saves and Files. Most settings apply at once; Save keeps
what you changed.

![The in-game menu's Render page over the intro movie](docs/images/menu.png)

### Mods and enhancements

Every mod is off, or at the Xbox's setting, unless the table says
otherwise; the rest of the options are in
[docs/playing.md](docs/playing.md#options). Open the in-game menu, go to
the page in the table and change the option; most apply at once, and Save
keeps them for the next start.
The wizard also asks for the render scale before it builds.

| Mod | Menu page | What it does | Default |
|---|---|---|---|
| **Render scale** | Render | Draws the 3D at a whole multiple of the Xbox's 640x480, with no fixed top: sharper, slower. | 1 |
| **Aspect ratio** | Render | Widescreen: 16:9, 16:10 or 21:9 show more of the stage at the sides instead of stretching it (from the next start). | 4:3 |
| **Anisotropic filtering** | Render | Sharper ground and walls seen at a slant: 2, 4, 8 or 16. | 0 |
| **Overscan crop** | Render | Crops the border an old TV hid, and zooms the rest (4:3 only). | 0 |
| **2D on guest grid** | Render | Keeps 2D art on the Xbox's pixel grid at render scale 2 and up, so tiled menus and HUD show no seams. | off |
| **Scaling filter** | Render | How the picture is stretched to the window: nearest is crisp, linear smooth, integer whole multiples only. | nearest |
| **Profile** | Shaders | A shader over the picture: crt-lottes, crt-lottes-fast or crt-hyllian for an old TV's look, fsr to upscale. | Off |
| **Master volume** | Audio | The whole game's sound, 0 to 100; 100 is as the game mixes it. | 100 |
| **Soften filter** | Mods | The game's blend of each pixel with its left neighbour: fine keeps it one screen pixel wide above 1x, on is the game's at every scale, off drops it. | fine |
| **Wide screen fixes** | Mods | Objects, lens flares and the loading frame drawn across the whole wide screen; each part can be turned off. | on when the aspect is wider than 4:3 |
| **Model colour fix** | Mods | Sets the shine colour the game leaves unset, so the 2-2 floater keeps its colours (from the next stage load). | on |
| **Stage select** | Mods | Adds "Open the stage select" to the title's main menu: the developers' hidden stage select. | off |
| **Draw distance** | Mods | Objects stay on screen further away instead of popping in at the game's cutoff: 1 to 4 times as far. | off (2x once on) |
| **Clamp diagonal speed** | Mods | Caps full diagonals (keyboard, or a pad with Square left stick) at straight speed, as in BLiNX 2. | off |
| **Speed readout** | Mods | Shows Blinx's run speed on screen: 1.00 straight, up to 1.69 on a full diagonal. | off |
| **Square left stick** | Controls | Maps a round stick to a square gate, so a pad's full diagonal runs 1.69x as fast as straight, as the keyboard's does. | on |

The pictures below come from the attract demo, run once per setting on a
Mac with Metal, so only the setting differs: the stock setting on the
left, the mod's on the right.

#### Render scale

The Xbox drew every game at 640x480. Render scale 3 draws the 3D at
1920x1440; the wizard asks for it, and Render > Render scale changes it
while you play.

![Blinx's face in the attract demo at render scale 1, as on the Xbox, and at render scale 3: smoother edges on the goggles, eyes and whiskers](docs/images/pair-scale.png)

#### Aspect ratio

Render > Aspect ratio > 16:9 keeps the game's height of view and shows
more of the stage at the sides. It takes effect at the next start, and is
not checked through the game yet.

![The attract demo at 4:3 and at 16:9, where the wider view shows more of the stage at both sides](docs/images/pair-aspect.png)

#### Anisotropic filtering

Render > Anisotropic filtering > 16 keeps a texture sharp where it runs
away from the camera, as a floor does.

![The grate behind Blinx with anisotropic filtering 0, as on the Xbox, and 16: the bars that run away from the camera stay sharper. Most of the demo looks the same either way](docs/images/pair-aniso.png)

#### Overscan crop

A still shows only a zoom. Its origin: a TV of the time hid a band around
the picture, so console games kept their HUD away from the border, and
some left junk there. Overscan crop cuts that band and fills the window
with the rest. It works at 4:3 only.

#### 2D on guest grid

Above render scale 1 the 3D gets sharper, but 2D art made of tiles (menus,
the HUD, fonts) can show thin seams where the tiles meet, because each tile
now samples between the Xbox's pixels. This keeps 2D on the Xbox's own
pixel grid, as at scale 1: no seams, blockier 2D art.

![The demo's BLiNX logo at render scale 3 with 2D on guest grid off, smoothed between the Xbox's pixels, and on, back on the Xbox's own blockier grid](docs/images/pair-snap.png)

#### Scaling filter

The Xbox drew for a TV; a window is larger, so the picture is stretched to
fit. Nearest keeps every pixel sharp, linear blends them for a softer
picture, and integer scales by whole multiples only, with a border, so
every pixel is the same size.

![Blinx's face with the nearest filter, every pixel sharp, and with linear, softer](docs/images/pair-filter.png)

#### Profile

Shaders > Profile > crt-lottes draws the picture like an old TV, with
scanlines and a shadow mask; crt-hyllian is another look, and fsr is
AMD's upscaler instead. The Shaders page tunes each one, and saves a chain
of them as a profile of your own.

![Blinx's face without a shader and with crt-lottes: scanlines and a shadow mask](docs/images/pair-crt.png)

#### Stage select

The game hides a stage select that no menu reaches. Turn on Mods > Stage
select, then pick "Open the stage select" at the title's main menu: any of
the 40 stages starts from there, and a card at the top left names the one
under the cursor. The cursor skips the four boss rushes, which hang on the
loading screen, and the one empty entry.

#### Draw distance

The game drops objects more than 400 units in front of the camera. At
480 lines that hid the pop-in; at render scale 2 and 3 the picture is
sharp enough to see things appear. Mods > Draw distance keeps them on
screen further out: twice the game's cutoff once it is on, up to four
times. It costs some speed.

<!-- TODO(screenshot): Mods > Draw distance, off and on, a stage with a long view -->
The attract demo's rooms all sit inside the game's cutoff, so a still of
it looks the same with the mod off and on; a picture waits for a stage
with a long view.

#### Clamp diagonal speed

No picture: it changes speed. BLiNX 1 runs full diagonals 1.69 times as
fast as straight, on the keyboard and on a pad with Square left stick (on
by default), because the game takes the speed from the stick's length and
a square's corner is longer than its side. BLiNX 2 capped that; this mod
caps it here too. One side effect: a diagonal tapped from the centre no
longer counts as shaking the stick.

#### Speed readout

A small card with Blinx's run speed: 1.00 at a full straight push, up to
1.69 on a full diagonal on the keyboard or a pad with Square left stick,
and the peak of about the last second. Outside a stage it shows the last
value. It was made to measure the mod above.

![The Speed readout card at the top left during the attract demo, reading 1.20 now and 1.22 peak](docs/images/speed-readout.png)

#### Square left stick

No picture: it changes the stick. On by default. The original Xbox pad's
stick moved in a square gate, so a diagonal reached the corner, and
BLiNX 1 ran it 1.69 times as fast. Today's pads have round gates and stop
short of the corner, so this maps a full push to the square's rim; drift
and smaller pushes keep their speed. To turn it off, open Controls >
Sticks and switch off Square left stick: diagonals then run at straight
speed on a round pad. Clamp diagonal speed caps every diagonal either
way.

## Build requirements and common gotchas

- About 15 GB free for the build, plus room for the installer.
- A Windows 10 or 11 PC, an Apple silicon Mac, or a Steam Deck or Linux PC
  (in Desktop Mode on the Deck).
- An internet connection for the first build (the tools download once).
- Your copy is the supported version (the box above).

The failures players hit most:

- **"Another release":** your disc is another region or revision than the
  NTSC-U, version 6 one. The build may stop at the very end, or the game
  misbehave; only the supported release is.
- **Mac: "the app is damaged" or cannot be opened:** that is Gatekeeper.
  Right-click the app and pick Open, once.
- **Steam Deck: the first launch shows only a notice for a few minutes:**
  it is downloading Proton; the notice closes when the game starts.

The rest: [docs/playing.md](docs/playing.md#troubleshooting).

## Report a bug

If the Windows linker reports an undefined symbol such as `sub_0009AD80_gen`, use the
[Windows build diagnostics](docs/windows-build-diagnostics.md) to identify the disc and the missing function.

[Open a bug report](https://github.com/apexJCL/blinx1-recomp/issues/new?template=bug_report.yml):
the form asks for what I need (your game version, the build version, where
you play, your settings and the logs). Never attach game files, a disc
image, a save or a built bundle. Problems with the wizard or the `./blinx1`
commands themselves go to
[xboxrecomp-cli's issues](https://github.com/apexJCL/xboxrecomp-cli/issues).

## More documentation

| Document | For |
|---|---|
| [docs/playing.md](docs/playing.md) | building by hand, installing, the options, the in-game menu, known issues, troubleshooting |
| [docs/ipad.md](docs/ipad.md) | building for your own iPad or iPhone, copying the game files, saves there |
| [docs/android.md](docs/android.md) | building for your own Android device, copying the game files, logs |
| [docs/developers.md](docs/developers.md) | how the port works, building from source, the toolchain and its pins, contributing |
| [Wiki](https://github.com/apexJCL/blinx1-recomp/wiki) | guides: [custom textures](https://github.com/apexJCL/blinx1-recomp/wiki/Custom-textures), [original bugs the Xbox hid](https://github.com/apexJCL/blinx1-recomp/wiki/Original-bugs-the-Xbox-hid) |

**Sister project.** [BLiNX 2: Masters of Time & Space](https://github.com/apexJCL/blinx2-recomp)
is recompiled with the same toolkit and build wizard.

## Legal

This repository contains **no game data and no game code**: no game files,
assets or saves, and no lifted (recompiled) game code. `src/recomp/gen/` is
generated on your machine by the pipeline and is never committed.

To build it you need your own legally obtained copy of BLiNX: the time
sweeper. The game and its assets belong to their respective owners; this
project is not affiliated with them. A bundle made by `blinx1 package`
contains your copy of the game and code generated from it: it is for your
own machines only, and is not yours to redistribute.

### License and credits

MIT, see [LICENSE](LICENSE). Parts of `src/main.c`, `src/recomp_manual.c`
and `CMakeLists.txt` started from xboxrecomp's MIT-licensed new-game
templates; the license file carries that notice too. The toolkit that the
build links in statically carries LGPL-2.1 APU code extracted from xemu: if
you distribute a built binary, read [NOTICE](NOTICE) first.

Built on [xboxrecomp](https://github.com/sp00nznet/xboxrecomp) by sp00nz.
The pad layer and the in-game menu come from the BLiNX 2 project.
