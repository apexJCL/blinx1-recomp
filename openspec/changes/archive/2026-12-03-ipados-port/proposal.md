## Why

The iPadOS spike (cat `openspec/changes/ipados-spike/spike.md`, cat
`84799f45`) found nothing in the toolkit that iOS rules out, and its M0 and
M0b device runs on an iPad Pro M4 settled the one open blocker:

- Without the Extended Virtual Addressing (EVA) entitlement, iOS grants a
  single PROT_NONE reservation of up to 5 GB and refuses 6 GB; with EVA,
  32 GB.
- The reserve-first guest layout (hold 4 GB, carve every view out of it)
  fits under that: every aperture placed, every mirror aliasing RAM,
  `phys_footprint` 1.8 MB for the whole hold.
- The app sandbox refuses `shm_open` (EPERM), so file mappings need Mach
  memory entries (toolkit `spike/ipados` `84644d9`).
- The MMIO trap, the timer thread's time-constraint policy and
  runtime-compiled Metal all work on the device, and
  `os_proc_available_memory` is 5.1 GB.

The BLiNX 2 spec built on it (cat `84799f45`,
`openspec/changes/ipados-port/`) was never started. The user chose
(2026-12-02) to port BLiNX 1 first, with the iOS layer in the toolkit so
every game reaches iPadOS with no per-game code beyond its entry and its
packaging. This change is that port, rebased onto today's toolkit
(`posix-host/portability` `6a44a495`), CLI and blinx `main` (`0d1cbf1`):
a BLiNX 1 build the user compiles, signs and installs on their own iPad,
playable with a game controller. Self-build only, never distributed.

Since the BLiNX 2 spec, a good part of its prerequisites landed (design,
"What moved"): every SDL host is on SDL3, the POSIX layout can
already hold the whole 4 GB window (Linux always, the Mac under
`RECOMP_EXT_VMA`), SDL gamepad hot-plug is in, and BLiNX 1's pad layer
plugs and unplugs pads on the emulated USB hub. The spike's two memory
commits did not land; both still apply cleanly.

## What changes

Three landings, each squash-merged on its own gate, so the shared Darwin
memory change ships and is proven before any iOS code exists.

**M1a: Darwin holds the whole guest window (toolkit only, no iOS code).**
- `xbox_MemoryLayoutInit` holds the whole 4 GB window on every Darwin host,
  as it already does on Linux (`g_span_whole_window`), and carves views out
  of it through the existing `span_release_for` in `layout_map_view` /
  `layout_commit_at`. One log line names the method, base and MB held on
  POSIX, as Windows logs it.
- File mappings fall back to Mach memory entries when `shm_open` is refused
  (cherry-pick `84644d9`, with `tests/filemap_mach`), plus `bced56a`
  (`vm_map` where the iOS SDK has no `mach_vm.h`).
- An early-reservation handoff, `xbox_MemoryReserveWindowEarly()`, that the
  iOS entry calls before UIKit starts and layout init adopts. Unused on
  macOS; a ctest drives it.

**M1b: iOS builds, BLiNX 1 boots to attract in the Simulator and on the
iPad.**
- The toolkit compiles for iOS: `TARGET_OS_OSX` guards on the AppKit
  import and the window level, `displaySyncEnabled`,
  `MTLStorageModeManaged` and `synchronizeResource:`; clamp-to-border
  sampling only on GPU families that have it; epoxy, `d3d8_gl.c`, the
  OpenSSL link and `pkg-config` leave the iOS build. The DSP56300 JIT has
  no iOS archive (and iOS forbids the JIT), so `XBOXRECOMP_APU_DSP` is off
  there and BLiNX 1 plays the stub mix.
- A title-agnostic iOS layer in the toolkit: `src/platform/ios_host.m`
  (early reservation, the `Documents/` layout, the `launch.env` shim, the
  open-file limit, `SDL_RunApp`) and `cmake/ios_app.cmake` (app bundle,
  Info.plist and entitlements templates), so a game's iOS branch is one
  function call.
- SDL3 for iOS, built static from the source tarball the CLI pins
  (`[toolchain] sdl3`, already supported by `pins refresh`), at the
  version the Mac uses (3.4.18), by a new `setup --ios` in the CLI.
- BLiNX 1: `game.toml` pins SDL3; `CMakeLists.txt` gains the iOS branch;
  `main.c` exports `recomp_title_main` on iOS; `packaging/ios/` holds
  `launch.env.default.ios` and the display name.
- Boot to attract (`RECOMP_INPUT_SCRIPT=@attract`) in the iPad Simulator,
  headless and then on Metal, and on the user's paired iPad on Metal.

**M2: the device as a player uses it.**
- Lifecycle: a presenter gate stops GPU work when the app leaves the
  foreground and reopens it on return; audio pauses and resumes; the
  window-close `exit(0)` never runs on iOS. The vblank schedule already
  restarts after a stall of more than 100 ms, so no clock code is added.
- Getting game files in: `Documents/` is visible in Files and Finder, and
  a first launch without them shows where to copy them instead of a fatal
  error.
- Controllers: pads already hot-plug through SDL3 and the pad layer; with
  none connected the app says one is needed.
- `docs/ipad.md`, the self-build guide.

## Non-goals

- Touch controls.
- BLiNX 2, Burnout 3 or any other game on iPad (they follow on the same
  toolkit layer).
- The DSP56300 audio effects on iOS.
- Mac Catalyst, "Designed for iPad", iPhone layout polish.
- Any distributed binary, TestFlight or App Store build.
- iPad-only enhancements, iCloud saves.

## Impact

- **Toolkit** (`ipados/ITEM` off `posix-host/portability` `6a44a495`):
  `src/kernel/xbox_memory_layout.c`, `src/platform/win32_compat.{c,h}`,
  `src/video/fb_present_metal.m`, `src/video/fb_present_sdl.c`,
  `src/d3d/nv2a_pb_metal.m`, `src/apu/apu_sdl.c`, the CMake of `d3d`,
  `kernel` and `video`, new `src/platform/ios_host.m`,
  `cmake/ios_app.cmake`, `cmake/ios/`, ctests `filemap_mach`, Darwin
  cases in `memory_layout_posix`, a `launch_env` parser test.
- **CLI** (`ipados/ITEM` off `main`, from M1b): `setup --ios` builds
  SDL3 for `iphoneos` and `iphonesimulator`; tests and `docs/`.
- **BLiNX 1** (`ipados/ITEM` off `main` `0d1cbf1`): `game.toml`,
  `CMakeLists.txt`, `src/main.c`, `packaging/ios/`, `docs/ipad.md`,
  `docs/env.md` iOS notes, the README's iPad paragraph.
- **Hosts.** macOS changes only the shape of its guest hold: the same
  guest offsets inside one held window. Nothing on disk carries a host
  address. Windows and Linux do not change (Linux already holds the whole
  window; the new code is `__APPLE__` only).
- **Legal.** No binary, game file, frame or save is committed or
  published. The iPad build exists only on the user's own device.
