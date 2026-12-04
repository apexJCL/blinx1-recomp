## Context

The evidence base is the spike (cat `84799f45`,
`openspec/changes/ipados-spike/spike.md`, device reports in
`runs/ipados-m0/device/` and `runs/ipados-m0/device-m0b/`) and the BLiNX 2
port spec in the same commit (`openspec/changes/ipados-port/`). This design
keeps that spec's decisions, rebased onto toolkit `6a44a495`, CLI `main`
(`af0c1e6`) and blinx `main` (`0d1cbf1`), and retargeted to BLiNX 1. Line
numbers are from those commits.

### What moved since the BLiNX 2 spec (toolkit `4e9a2f2` to `6a44a495`)

| Then | Now |
|---|---|
| Prerequisite: `sdl3-migration` | Done. `find_package(SDL3 3.2 CONFIG REQUIRED)` in `src/{apu,d3d,input,video}/CMakeLists.txt`; the audio backend is `src/apu/apu_sdl.c`; `src/platform/sdl_env.h` maps the old driver variables. The Mac has Homebrew `sdl3` 3.4.18 (plus `sdl2-compat` 2.32.74 for `[package] brew`). The CLI pins an SDL3 source tarball from `[toolchain] sdl3` ("for hosts with no SDL3 package (and iOS)", `pins.py:229`, CLI 0.11.0), but `setup` builds nothing from it, and blinx sets no `[toolchain] sdl3`. |
| POSIX layout: a span capped at 2 GB; windows claimed outside it | The span can hold the whole 4 GB window (`g_span_whole_window`, `xbox_memory_layout.c:147`), and `layout_map_view` / `layout_commit_at` already release the slice they map through `span_release_for` (`:168`, `:349`, `:367`). Linux always holds the whole window; the Mac only with `RECOMP_EXT_VMA` (`:4093-4101`). The mirror loop skips its own free when the window is whole (`:5003`); shutdown releases the span with its size (`:5251`). POSIX logs no method line; Windows does (`:4150`). |
| Spike commits `bced56a`, `84644d9` | Still only on `spike/ipados` (base `a6d1d28f`). Both apply to `6a44a495` with no conflict (no-commit cherry-pick, reverted). |
| Darwin fixed views | `f7d6b360`: a failed fixed view gives its placeholder back; ctest `win32_compat_posix`. |
| Metal compile errors on iOS | Still: `#import <AppKit/AppKit.h>` (`fb_present_metal.m:47`), `fbm_window_level`'s `NSWindow` (`:968`), `displaySyncEnabled` (`:245`, `:287`), `MTLStorageModeManaged` (`fb_present_metal.m:367`, `nv2a_pb_metal.m:756`), `synchronizeResource:` (`nv2a_pb_metal.m:4534`). New since: `MTLSamplerAddressModeClampToBorderColor` and `borderColor` (`nv2a_pb_metal.m:2014`, `:2254`). Already iOS-aware: BC sampling (`:493-497`), `metal_compile.m` availability checks. |
| Metal view | `SDL_Metal_CreateView` / `SDL_Metal_GetLayer` (`fb_present_metal.m:229`): the UIKit path needs no change. |
| SDL pads open at init only | Hot-plug is in: `SDL_EVENT_GAMEPAD_ADDED` / `REMOVED` (`xinput_device.c:278`). BLiNX 1's pad layer (`src/pad_slots.c`, change `blinx1-pad-layer`) plugs and unplugs pads on the emulated USB hub. |
| Window close `exit(0)` | `fb_present_sdl.c:1526`, `:1538`. |
| Vblank restart | `kernel_bridge.c:3986-4052`, `kernel_pacing.c:40`; `tests/vblank_schedule` has a 150 ms stall case. |
| CMake | Non-Windows still requires epoxy through `pkg-config` and builds `d3d8_gl.c` (`src/d3d/CMakeLists.txt:51-70`), and links `OpenSSL::Crypto` (`src/kernel/CMakeLists.txt:159`). librashader is already off on iOS (`cmake/librashader.cmake:116`). The DSP56300 JIT has no iPadOS archive, so `XBOXRECOMP_APU_DSP` defaults OFF there (`CMakeLists.txt:81`). |
| W^X | Guest execute requests map without `PROT_EXEC` (`win32_compat.c:1648`): nothing needs `MAP_JIT`. |

### BLiNX 1

| Fact | Source |
|---|---|
| Title `0x4D530013`, NTSC-U v6; `game_files/default.xbe`; the dump is 1.1 GB | `game.toml` `[xbe]`, `[data]` |
| Section paging: the layout maps 128 MB for 64 MB of RAM; 27 of 28 mirrors (mirror 16 overlaps the contiguous window and is skipped), 3584 MB covered | `main.c:775`, `runs/ITEM/s12-probe/game-stdio.log` |
| `int main` calls `recomp_env_init` first; the POSIX window owns the main thread and the guest runs on `guest-main` (`xbox_HostWindowMain`) | `main.c:1059-1080` |
| The macOS app bundles the dump in `Resources/game_files`; its launcher sets `RECOMP_GAME_FILES`, `RECOMP_HDD_DIR`, `RECOMP_CONFIG`, `RECOMP_STDIO_LOG`, keeps 10 logs, raises the open-file limit to min(hard, 10240) and `cd`s to `logs/` (where `xbox_kernel.log` opens) | `packaging/macos/BLiNX1.in` |
| macOS launch defaults: `RECOMP_PB_BACKEND=metal`, `RECOMP_KEYBOARD=1`, `LOG_KEEP=10`. Host pads are in by default (`RECOMP_HOST_PAD` unset) | `packaging/launch.env.default.macos`, `docs/env.md` |
| Options: `config/config.toml` over `config.default.toml` beside the executable; key `RECOMP_CONFIG` (alias `RECOMP_ENHANCE_CONFIG`) | `CMakeLists.txt` (config.default copy), toolkit `recomp_env.h:91` |
| The cache partition lives in RAM, up to 750 MB | `docs/env.md`, `RECOMP_STORAGE_RAM_CACHE` |
| No `golden.json`. Presets `@skip-intro` (idle on the title) and `@attract` (waits for the demo: `wait open demoplay`) | `game.toml` `[golden]`, `src/pad_input.c:152-170` |
| `[build] targets` and `[package] targets` have no iOS | `game.toml` |
| `src/recomp/gen/` is untracked; `blinx1 analyze` then `blinx1 recomp` make it, the same C for every host | `.gitignore`, `game.toml [pipeline]` |

User decisions (2026-12-02): BLiNX 1 first; the iOS layer in the toolkit,
title-agnostic; self-build only, never distributed; no review pass; merges
by the orchestrator after the gates and a review. Carried from
2026-10-06: a free account works (7-day re-sign), a paid one is
recommended; v1 needs a controller.

## Goals / non-goals

- Goals: the Darwin whole-window hold lands alone with BLiNX 1 unchanged
  on the Mac; BLiNX 1 boots to attract in the iPad Simulator (headless,
  then Metal) and on the user's iPad; then plays there with a controller
  and survives background and foreground. No host but macOS (the shape of
  the hold) changes behaviour. The iOS code carries no game data.
- Non-goals: see the proposal.

## Decision 1: Darwin holds the whole window, as Linux does

`xbox_MemoryLayoutInit`'s POSIX branch already has the mechanism; only the
switch changes:

```c
#if defined(__linux__) || defined(__APPLE__)
        const int whole_window = 1;
#else
        const int whole_window = ext_vma_span(g_span_size) != 0;
#endif
```

The span becomes `1 << 32` held PROT_NONE, RAM maps at its head, and every
mirror, the contiguous window, the tiled aperture and the device apertures
are carved through `span_release_for`. With `RECOMP_EXT_VMA` the existing
hand-over to `guest_vmem` (`:5030-5046`) is unchanged.

- **Why all of Darwin, not only iOS.** The Mac shape works only while
  nothing sits at base + `0x80000000`..`0xFF100000`. Catalyst lost that
  race in one of two spike runs. One shape on both hosts also means the Mac
  runs and ctests test the code the iPad runs.
- **Early window.** UIKit, Metal and SDL map memory before the title's
  entry would reach layout init. `xbox_MemoryReserveWindowEarly()`, called
  by the iOS entry first thing, reserves the 4 GB; layout init adopts it
  (`g_span_base` set, no second `VirtualAlloc`) and logs "early window
  adopted". If it fails, the entry starts UIKit only to show "could not
  reserve the 4 GB guest window" with the size asked,
  `os_proc_available_memory` and the largest free gap, and runs no guest
  code. No fallback to the span.
- **Log.** POSIX gets the Windows line: `guest window reservation: <held
  window | early window adopted | span>, base %p, %zu MB held`.
- **128 MB.** BLiNX 1 maps 128 MB, so mirror 16 is skipped as today. The
  requirement is the same mirror set and skip list as before (27 of 28),
  not a count.
- **Comment.** The Linux note "The Mac places bottom-up and keeps the
  stock span" goes.

Cost: it changes the macOS layout for every title, so BLiNX 1 Mac runs
gate it, and a BLiNX 2 Metal golden on the Mac is the targeted cross-game
check (the round sweeps the rest). Windows and Linux compile the same code
as before.

## Decision 2: Mach memory entries where shm_open is refused

Cherry-pick `bced56a` and `84644d9` as they are. On `TARGET_OS_IPHONE` a
refused `shm_open` falls back to
`mach_make_memory_entry_64(MAP_MEM_NAMED_CREATE)`, views map with
`vm_map(copy=FALSE)` and `VM_FLAGS_FIXED` (refuse, never replace). macOS
keeps `shm_open` unless `w32_filemap_force_mach(1)` is called, which only
the ctest does. The Darwin cases of `memory_layout_posix` run both ways.

## Decision 3: build, SDL3 and the app bundle

- `cmake -G Xcode -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_ARCHITECTURES=arm64
  -DCMAKE_OSX_DEPLOYMENT_TARGET=17.0`; the Simulator with `-sdk
  iphonesimulator` at build time. `DEVELOPER_DIR` is set to Xcode per
  command; Mac gate builds keep CommandLineTools.
- Signing: automatic, team from `-DCMAKE_XCODE_ATTRIBUTE_DEVELOPMENT_TEAM`
  on the command line only, never committed.
- **SDL3:** `[toolchain] sdl3 = "3.4.18"` in `game.toml`; `blinx1 pins
  refresh` writes the tarball's URL and sha256 into
  `config/setup-pins.json`. A new CLI `setup --ios` downloads it, checks
  the sha256 and builds it static (`SDL_STATIC=ON`, `SDL_SHARED=OFF`) for
  `iphoneos` and `iphonesimulator` into `external/sdl3-ios/<sdk>/`. The
  game's configure passes that prefix in `CMAKE_PREFIX_PATH`, and the
  toolkit's `find_package(SDL3 3.2 CONFIG)` is unchanged. The CLI is the
  shared layer for every game's toolchain, which is why this is not a
  blinx script.
- **Toolkit CMake under `if(IOS)`:** no epoxy, no `pkg-config`, no
  `d3d8_gl.c` (the pushbuffer path renders; the HLE GL entry points stay
  unreferenced), no OpenSSL link: no toolkit source includes
  `openssl/` at `6a44a495`, so the link is stale on every POSIX host.
  Dropping it there too is a follow-up for the round (the Mac and Linux
  builds and `[package] brew` lists change with it). `XBOXRECOMP_APU_DSP` is
  already OFF without an archive; an explicit ON (BLiNX 1's `stock_cmake`)
  warns and builds OFF, which is the intended result.
- **`cmake/ios_app.cmake`** (toolkit): `xboxrecomp_ios_app(<target> NAME
  <display name> BUNDLE_ID <id> LAUNCH_ENV <file> [CONFIG_DEFAULT <file>]
  [EVA])` makes the target a `MACOSX_BUNDLE` from `cmake/ios/Info.plist.in`
  with `UIFileSharingEnabled`, `LSSupportsOpeningDocumentsInPlace`,
  landscape orientations, `GCSupportsControllerUserInteraction`,
  `GCSupportedGameControllers` (extended gamepad) and `UILaunchScreen`;
  copies the launch defaults as `launch.env.default` and
  `config.default.toml` into the bundle beside the executable (where
  `recomp_exe_dir` finds it); and, with `EVA`, signs with
  `cmake/ios/eva.entitlements` (paid teams only; off by default). The
  icon slot is empty: no game art in the repo.
- **BLiNX 1:** `if(IOS)` in `CMakeLists.txt` calls it with
  `NAME "BLiNX1"`, `BUNDLE_ID ${IOS_BUNDLE_ID}` (cache, default
  `com.example.blinx1`, which the user overrides),
  `LAUNCH_ENV packaging/ios/launch.env.default.ios` and the existing
  `packaging/config.default.toml`. `IOS_EVA` (default OFF) passes `EVA`.
- Not yet a CLI build target. M1b builds with the documented `cmake`
  lines; an `ios` target in `[build] targets` comes with the guide in M2
  if it pays for itself (Open questions).

*Alternative rejected:* a hand-kept `.xcodeproj` like the probe's. The
generated sources and the toolkit targets belong to CMake.

## Decision 4: the entry and SDL isolation

`src/platform/ios_host.m` (toolkit) defines `main` on iOS with
`SDL_MAIN_HANDLED`. In order: the early window (D1), the Documents layout
and the `launch.env` shim (D5), then `SDL_RunApp(argc, argv,
recomp_title_main, NULL)`. The game's `main.c` declares
`recomp_title_main` in place of `main` under `TARGET_OS_IPHONE`; its body
does not change, so `recomp_env_init` still runs first and the POSIX
window path (`xbox_HostWindowMain`, guest on `guest-main`) is the macOS
one. If iOS's no-work-after-the-lifecycle-event rule bites,
`SDL_MAIN_USE_CALLBACKS` in the same file is the fallback.

New SDL calls live only where SDL lives today: `fb_present_sdl.c`,
`fb_present_metal.m`, `apu_sdl.c`, `xinput_device.c`, `keyboard_sdl.c`
and `ios_host.m`. Lifecycle reaches the rest of the toolkit as plain C
(`xbox_HostSuspend`, `xbox_HostResume`).

## Decision 5: Documents layout and the launch.env shim

`ios_host.m`, before `recomp_env_init` (it reads the environment once):
1. Resolve `Documents/`; create `game_files/`, `hdd/`, `config/`, `logs/`;
   set `NSURLIsExcludedFromBackupKey` on `game_files/`.
2. Apply `Documents/config/launch.env` if present, then the bundle's
   `launch.env.default`, in the macOS launcher's format (`KEY=VALUE`,
   `#` comments), each key with `setenv(k, v, 0)`: a key already set (an
   Xcode scheme, `devicectl --environment-variables`, the earlier file)
   wins. The user file goes first so it beats the defaults, as
   `BLiNX1.in` loads it last with `export`. No `getenv` in the shim.
3. With `setenv(…, 0)`: `RECOMP_GAME_FILES=<Documents>/game_files`,
   `RECOMP_HDD_DIR=<Documents>/hdd`,
   `RECOMP_CONFIG=<Documents>/config/config.toml`,
   `RECOMP_STDIO_LOG=<Documents>/logs/game-<stamp>.log`. These are the
   keys `BLiNX1.in` sets; saves land in `Documents/hdd`, visible in Files.
4. Keep the newest `LOG_KEEP` (default 10) `game-*.log`. `LOG_KEEP` is a
   toolkit `recomp_env` config row, read with `recomp_env`: the shim has no
   `getenv`, hand-written or not (M1b review).
5. Raise `RLIMIT_NOFILE`'s soft limit to min(hard, 10240), as the launcher
   does.
6. `chdir(<Documents>/logs)`, where `xbox_kernel.log` opens.

`packaging/ios/launch.env.default.ios` (BLiNX 1): `RECOMP_PB_BACKEND=metal`,
`RECOMP_KEYBOARD=1`, `LOG_KEEP=10`, comments as the macOS file. One new
`recomp_env` key, the toolkit's `LOG_KEEP`; `docs/env.md` gets iOS notes on `RECOMP_PRESENT_VSYNC`
and the path keys.

Game files are not bundled, unlike the macOS app: 1.1 GB in every install
would slow each deploy, and `Documents/` survives rebuilds and re-signs.
Agents copy them with `simctl get_app_container` (Simulator) and `devicectl
device copy to --domain-type appDataContainer` (iPad).

## Decision 6: Metal guards

- `#if TARGET_OS_OSX` around the AppKit import and `fbm_window_level`
  (a no-op returning 0 on iOS), `displaySyncEnabled`, and the
  `MTLStorageModeManaged` / `synchronizeResource:` branches. iOS uses
  Shared and forces `s_unified = 1`: every iPad GPU is unified, and the
  Simulator, which reports `hasUnifiedMemory = NO`, works with Shared
  (probe).
- Clamp-to-border: on iOS, only where the device's GPU family supports
  border colours (checked once with `supportsFamily:` at init and logged);
  elsewhere `address_mode` returns clamp-to-edge, the fallback it already
  has for colours Metal cannot give. macOS is unchanged.
- `RECOMP_PRESENT_VSYNC=0` is a no-op on iOS (documented). ProMotion:
  `presentDrawable:afterMinimumDuration:` at 1/60 s, so a 120 Hz panel does
  not judder.
- The layer letterboxes 4:3 inside the safe area from
  `SDL_GetWindowSizeInPixels`, which covers multitasking resizes.

None of this changes macOS, so D3D11 has nothing to mirror ("no
follow-up" in TASKS.md).

## Decision 7: lifecycle (M2)

- `xbox_HostSuspend()`, from an `SDL_AddEventWatch` on
  `SDL_EVENT_WILL_ENTER_BACKGROUND` (SDL delivers it inside the UIKit
  callback): close a presenter and executor gate, wait bounded for
  in-flight command buffers, pause the audio device
  (`SDL_PauseAudioStreamDevice`), record the time. Guest threads are not
  stopped; iOS freezes them.
- `xbox_HostResume()` on `SDL_EVENT_DID_ENTER_FOREGROUND`: reopen, resume
  audio. No vblank rebase: both loops restart their epoch after 100 ms
  behind, counted once as `XBOX_PROF_SCHED_RESTART`. `tests/vblank_schedule`
  gains a 30 s gap case that pins it.
- `SDL_EVENT_TERMINATING` flushes logs; `SDL_EVENT_LOW_MEMORY` logs. The
  window-close `exit(0)` is compiled out on iOS.
- `SDL_HINT_AUDIO_CATEGORY=playback` before the stream opens, so the
  silent switch does not mute the game; interruptions take the pause path.
- Saves: iOS may kill a suspended app. Writes go straight through `write`;
  a save torn by a kill is a crash on any host, documented. With the RAM
  cache on, the cache partition is lost on a kill, which it is on every
  host at exit.

## Decision 8: controllers and first run (M2)

- Pads: nothing to add for hot-plug. The no-pad notice: if no pad and no
  keyboard is present 3 s after the title first reads input, the presenter
  shows "Connect a game controller" until one connects. Toolkit, so every
  game gets it.
- First run: if `Documents/game_files/default.xbe` is missing, `ios_host.m`
  shows a static screen before any guest memory work: where to copy the
  files (Files > On My iPad > BLiNX1 > `game_files`, or Finder's device
  pane) and which file it looks for (the XBE path comes from
  `RECOMP_GAME_FILES`, so no game name is hardcoded; the display name
  comes from the bundle). It rechecks on foreground. Other hosts keep the
  fatal error.

## Risks / trade-offs

- **The 5 GB grant may be cumulative.** Later Metal and SDL mappings and
  the 750 MB RAM cache may count against it. Mitigation: reserve first,
  record `os_proc_available_memory` and `phys_footprint` in a stage on the
  device, the clear failure screen, the paid/EVA recommendation.
- **Mac layout change.** Same guest offsets, new hold shape; lands alone
  (M1a) behind BLiNX 1 Mac runs and the targeted BLiNX 2 golden.
- **No DSP on iOS.** BLiNX 1 plays the stub mix: no game reverb. The guide
  says so.
- **Free accounts re-sign every 7 days.** `Documents/` survives a re-sign;
  deleting the app deletes game files and saves.
- **Debugging.** lldb stops on every trapped MMIO access; the guide gives
  `process handle SIGBUS -n false -p true -s false` and the
  `ignored-exceptions EXC_BAD_ACCESS` setting.
- **No device CI.** Device runs are manual, driven with `devicectl`.

## Migration plan

1. M1a: toolkit `ipados/ITEM`, cherry-picks, D1, ctests; gates;
   review; squash-merge. No blinx change.
2. M1b: toolkit iOS compile and layer, CLI `setup --ios`, blinx iOS branch;
   Simulator and iPad attract; gates; review; squash-merge the three.
3. M2: lifecycle, notices, first run, guide; device checklist; merge.
4. Rollback: each landing is one squash commit. Reverting M1a restores the
   Mac span; M1b and M2 are additive to iOS.

## Open questions

- An `ios` entry in `[build] targets` (and `xbr build ios`), or the
  documented `cmake` lines only: decide in M2 with the guide.
- Dropping the stale OpenSSL link on macOS and Linux as well (D3).
- The display name and bundle-id placeholder are BLiNX 1's; a shared
  `[ios]` table in `game.toml` once a second game follows.
