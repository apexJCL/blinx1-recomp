Branches `ipados/ITEM`: toolkit off `posix-host/portability` `6a44a495`,
blinx off `main` `0d1cbf1`, the CLI off `main` when M1b needs it. Worktrees
`wt/ITEM/{xboxrecomp,blinx,xboxrecomp-cli}`. iOS commands set
`DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` per command;
Mac gate builds keep `/Library/Developer/CommandLineTools` and run under
`lockf -t 3600 ~/.recomp-mac.lock`. `df -h /` before anything that writes
more than 1 GB. No sound on the Mac (`SDL_AUDIODRIVER=dummy`). The signing
team is passed on the command line only. Device runs use `xcrun devicectl`
(install, launch, copy to and from the app's data container). Runs and
screenshots go to `runs/ipados-port/`, never into a repo.

Gates follow the 2026-12-02 merge rule: build on the Mac, targeted ctests,
BLiNX 1 runs that exercise the change, `uv run pytest scripts` and ruff
when blinx changes, the CLI's pytest and ruff when it changes; the release
round sweeps the other games and OSes. Every merge gets a review.

## 0. Prerequisites (recorded)

- [x] 0.1 SDL3 migration done: toolkit `find_package(SDL3 3.2)`,
  `apu_sdl.c`; Mac Homebrew `sdl3` 3.4.18. The CLI pins SDL3 source from
  `[toolchain] sdl3` (CLI 0.11.0) but does not build it
- [x] 0.2 Spike commits `bced56a`, `84644d9` not on
  `posix-host/portability`; both apply cleanly to `6a44a495`
- [x] 0.3 Whole-window POSIX span already in (Linux; Mac under
  `RECOMP_EXT_VMA`); SDL gamepad hot-plug in; BLiNX 1 pad layer hot-plugs

## 1. M1a toolkit: Darwin memory (D1, D2), merged alone

- [x] 1.1 Cherry-pick `bced56a` and `84644d9` (with `tests/filemap_mach`)
  (toolkit `92145a2b`, `c4c894ef`; `4b1b586e` fixes them for table
  HANDLEs, which landed after the spike base, and inherits Mach views shared)
- [x] 1.2 `xbox_memory_layout.c`: `whole_window = 1` on `__APPLE__` as on
  Linux; drop the "Mac keeps the stock span" note; the POSIX method line
  (`held window` / `early window adopted` / `span`, base, MB held)
- [x] 1.3 `xbox_MemoryReserveWindowEarly()` and its adoption by layout
  init; unused on macOS
- [x] 1.4 Darwin cases in `tests/memory_layout_posix`: the window is held
  and logged; RAM, the mapped mirrors (same skip list at 64 and 128 MB),
  the contiguous window, the tiled and device apertures lie inside it at
  base + VA; init after shutdown succeeds; an early window is adopted;
  each with `shm_open` and with `w32_filemap_force_mach(1)`
- [x] 1.5 Mac build; `tests/posix_ctest.sh build/posix-ctest` 0 FAIL
  (`memory_layout_posix`, `kernel_memory_posix`,
  `kernel_memory_bridge_posix`, `win32_compat_posix`, `filemap_mach`)
- [x] 1.6 BLiNX 1 on the Mac against the toolkit worktree: headless and
  Metal `RECOMP_INPUT_SCRIPT=@attract` reach the demo; the layout log shows
  the held window and 27/28 mirrors; `RECOMP_EXT_VMA=1` still boots
- [x] 1.7 Targeted cross-game check: one BLiNX 2 Metal golden on the Mac
  (the layout changes for every Mac title). A BLiNX 1 Windows `@attract`
  run on the PC shows the excluded path builds and boots
  Results (toolkit `8c06df30`, 2026-12-02): `posix_ctest` 202 pass, 0
  FAIL. BLiNX 1 Mac headless, Metal and `RECOMP_EXT_VMA=1`: `held window,
  base 0x7000000000, 4096 MB held`, 27/28 mirrors, demo opened at about 27
  s. BLiNX 2 `golden run attract --backend metal`: pass. BLiNX 1 on the PC
  (native Windows, D3D11, `@attract`, 90 s): placeholder window, 27/28,
  demo at 26.6 s, 0/3439 present mismatches. Runs in
  `runs/ipados-port/m1a/`.
- [x] 1.8 Review; squash-merge (orchestrator); post-merge steps (toolkit ec025fe2, 2026-12-03)

## 2. M1b toolkit: iOS compiles (D3, D6)

- [x] 2.1 Rebase onto `posix-host/portability` after M1a
- [x] 2.2 `fb_present_metal.m`: AppKit import and `fbm_window_level`
  under `TARGET_OS_OSX`; `displaySyncEnabled` macOS only; Shared storage
  and `s_unified = 1` on iOS
- [x] 2.3 `nv2a_pb_metal.m`: Managed and `synchronizeResource:` macOS
  only; clamp-to-border on iOS only where `supportsFamily:` says so, else
  clamp-to-edge, logged once
- [x] 2.4 CMake `if(IOS)`: no epoxy, `pkg-config`, `d3d8_gl.c` or OpenSSL
  link; `XBOXRECOMP_APU_DSP` OFF quietly
- [x] 2.5 Every toolkit target builds for `iphoneos` and
  `iphonesimulator` (arm64) against the SDL3 from 3.1; the Mac build is
  unchanged

## 3. M1b CLI: SDL3 for iOS (D3)

- [x] 3.1 `setup --ios`: download the `[toolchain] sdl3` tarball from
  `setup-pins.json`, check its sha256, build static for `iphoneos` and
  `iphonesimulator` into `external/sdl3-ios/<sdk>/`; idempotent; refuses
  without Xcode
- [x] 3.2 Tests, `docs/` (setup and manifest), CHANGELOG; `uv run pytest
  tests`, ruff

## 4. M1b toolkit iOS layer and BLiNX 1 (D3, D4, D5)

- [x] 4.1 Toolkit `cmake/ios_app.cmake` and `cmake/ios/{Info.plist.in,
  eva.entitlements}`: `xboxrecomp_ios_app(<target> NAME BUNDLE_ID
  LAUNCH_ENV [CONFIG_DEFAULT] [EVA])`
- [x] 4.2 Toolkit `src/platform/ios_host.m`: `main` with
  `SDL_MAIN_HANDLED`; early window and its failure screen; Documents dirs,
  backup exclusion; `launch.env` then `launch.env.default` with
  `setenv(k, v, 0)`; the four path keys; log rotation; `RLIMIT_NOFILE`;
  `chdir` to `logs/`; `SDL_RunApp(..., recomp_title_main, NULL)`
- [x] 4.3 Ctest for the `launch.env` parser and the set-if-unset order
  (macOS)
- [x] 4.4 blinx `game.toml`: `[toolchain] sdl3 = "3.4.18"`; `blinx1 pins
  refresh` updates `config/setup-pins.json`
- [x] 4.5 blinx `CMakeLists.txt` `if(IOS)`: `xboxrecomp_ios_app`,
  `IOS_BUNDLE_ID` (default `com.example.blinx1`), `IOS_EVA` (OFF),
  `CMAKE_PREFIX_PATH` to `external/sdl3-ios/<sdk>`; `.gitignore`
  `build-ios*/`
- [x] 4.6 blinx `src/main.c`: `recomp_title_main` in place of `main` under
  `TARGET_OS_IPHONE`; `packaging/ios/launch.env.default.ios`
  (`RECOMP_PB_BACKEND=metal`, `RECOMP_KEYBOARD=1`, `LOG_KEEP=10`);
  `docs/env.md` iOS notes (`LOG_KEEP` becomes a toolkit config row, see
  the review fixes under 4.10); `scripts/test_gitignore.py` and
  `test_config_default.py` stay green
- [x] 4.7 (deferred to M2 as 5.7; done there) Simulator (iPad), **headless**: `RECOMP_HEADLESS=1`,
  `RECOMP_PB_BACKEND=cpu`, `RECOMP_INPUT_SCRIPT=@attract`; game files via
  `simctl get_app_container`; the log shows the early window adopted, the
  Mach mappings and the demo reached
- [x] 4.8 (deferred to M2 as 5.7; done there) Simulator, **Metal**: the same script, windowed, letterboxed;
  screenshot
- [x] 4.9 **The paired iPad**, Metal, no EVA: signed build installed with
  `devicectl`, game files copied into its data container, launched with
  `RECOMP_INPUT_SCRIPT=@attract`; the demo reached, no crash; log,
  `os_proc_available_memory` and `phys_footprint` pulled
  M1b notes (toolkit `ipados/ITEM`, 2026-12-03): 2.1 rebased onto
  `d82ac9e3`. 2.5 covers the libraries and the app; the ctest executables
  are not built for iOS. The SDK is picked at configure time
  (`-DCMAKE_OSX_SYSROOT=iphoneos|iphonesimulator`), not with `-sdk` at build
  time, because each SDK has its own SDL3 prefix. 4.4: the `sdl3` pin was
  written with the CLI's `sdl3_pin` and not with `pins refresh`, which would
  also move llvm-mingw and `uv.lock`. Layout init also logs `RAM backing:
  Mach memory entry | shm_open` on Darwin.
  4.9 (iPad Pro 11" M4, signed, no EVA): `early window adopted, base
  0x7000000000, 4096 MB held`, `RAM backing: Mach memory entry`, 27/28
  mirrors, Metal on the Apple M4 GPU, demo opened at 26.5 s, no crash;
  `os_proc_available_memory` about 4140 MB, `phys_footprint` about 1 GB.
  Runs are in `runs/ipados-ITEM/device/`.
  4.7 and 4.8 are blocked: on this Mac, `simctl launch` hangs for every
  app, Safari and Settings included, on the iOS 26.2 and 26.3 runtimes.
  The Simulator build installs.
  Still blocked at the review-fix round (2026-12-03): `simctl launch` of
  Settings on the booted 26.3 device times out after 45 s; two
  CoreSimulatorService processes are up (one root, one user) since
  2026-12-02 22:25. Unblocking needs the user: restart CoreSimulatorService
  (or reboot), or agree to defer 4.7 and 4.8 to M2. Until one of those,
  4.10 is not met: the Simulator branch (Shared storage with
  `hasUnifiedMemory=NO`, the arm64-only `iphonesimulator` SDL3), headless
  CPU under `SDL_RunApp` and the letterboxed Simulator present are
  untested. The Simulator build of the fix round links.
- [x] 4.10 Gates: 1.5 and 1.6 again on the rebased toolkit; Simulator and
  unsigned `iphoneos` builds; 4.7 to 4.9; `grep 'SDL_'` on the diff hits
  only the files D4 names; blinx pytest and ruff; CLI pytest and ruff.
  review; squash-merge the three
  M1b review fixes (2026-12-03): `LOG_KEEP` is a toolkit config row
  (`recomp_env.h`) and `ios_host.m` reads it with `recomp_env`, which
  makes that the first read of the environment, after every key the
  entry sets; `launch_env_lookup` (a hand-written `getenv`) is gone (D5).
  `launch_env_apply` refuses a line over 4094 bytes whole instead of
  reading its tail as a line (ctest case). `memory_layout_posix` checks
  that an early window init never adopted is released at shutdown. The
  `ios_app.cmake` header names configure-time SDK selection. The squash
  body says the vm_map and Mach memory-entry commits, marked spike, are
  the product path as reviewed in M1a. `launch_env.c` now builds in
  `platform` on Linux too (`st_mtim`); no Linux build ran on the branch,
  so the round sweep's Linux leg must not be skipped.
  iPad rerun on toolkit 4ffdb562 with `LOG_KEEP=2` from devicectl: one old
  log kept beside the new one; early window adopted, Mach memory entry,
  27/28 mirrors, demo opened at 26.35 s, `phys_footprint` 978 to 1057 MB
  (`runs/ipados-ITEM/device/m1b-fix/`).
  Merged 2026-12-03 without 4.7 and 4.8: `simctl launch` hangs on this Mac
  for every app (Safari and Settings too) on the iOS 26.2 and 26.3
  runtimes, and the device run (4.9) passed. Toolkit ec025fe2 (M1a) and
  a24d0106 (M1b), CLI 4713c4d.

## 5. M2: lifecycle (D7)

- [x] 5.1 `xbox_HostSuspend` / `xbox_HostResume` (plain C): presenter and
  executor gate, bounded wait for in-flight command buffers, audio pause
  and resume
- [x] 5.2 Presenter event watch on `WILL_ENTER_BACKGROUND`,
  `DID_ENTER_FOREGROUND`, `TERMINATING`, `LOW_MEMORY`;
  `SDL_HINT_AUDIO_CATEGORY=playback`; interruptions pause
- [x] 5.3 Window-close `exit(0)` compiled out on iOS
- [x] 5.4 `tests/vblank_schedule`: a 30 s gap, one restart, no burst
- [x] 5.5 Simulator and iPad: Home and back in attract and in a stage,
  30 s away: no crash, one `SCHED_RESTART` in `RECOMP_TRACE=pacing`, audio
  resumes
  User round on the iPad (2026-12-03, `runs/ipados-ITEM/device/user-round/`):
  Home in a stage 36.4 s, then 4.2 s; five more on the fixed build, up to
  84.5 s. Each `[HOST] foreground` is followed by the APU consuming again.
  Once, the game came back drawn in a portrait rectangle (SDL's window
  kept the app switcher snapshot's size; `resume-viewport.png`). Toolkit
  ba83ee9b refits SDL's window to the scene and logs `[IOS] window refit`.
  The glitch did not recur in those five resumes. On the EVA build it did:
  the window came back at the scene's size with only SDL's root view in
  portrait (970x1408), which that refit never moved (it set only the
  window), so it fired every frame and the picture stayed broken. Toolkit
  6ea2934b sets the root view too: 4 resumes, 5 refits, then quiet, and
  the picture fit each time (`runs/ipados-ITEM/eva/refit-fix/`).

- [x] 5.6 The iPad shows the status bar though `Info.plist.in` sets
  `UIStatusBarHidden`: try `UIViewControllerBasedStatusBarAppearance =
  false`, or hide it from SDL's view controller; check on the iPad
- [x] 5.7 The Simulator runs deferred from 4.7 and 4.8, once
  CoreSimulatorService is restarted (or the Mac rebooted): build in
  `build-ios-sim` with `-DCMAKE_OSX_SYSROOT=iphonesimulator`
  M2 notes (toolkit `78600ba1` and blinx `ipados/ITEM`, 2026-12-03):
  5.1 `src/platform/host_lifecycle.{h,c}` in `platform` (POSIX): Suspend
  closes the gate, runs the hooks with a 500 ms deadline in registration
  order (the CAMetalLayer present, the Metal executor, the SDL audio
  device), flushes the logs and prints `[HOST] background`; Resume opens
  the gate, runs them in reverse and prints `[HOST] foreground after N s
  away`. The executor's one commit (`flush`) waits at `xbox_HostGate` on
  iOS, and both Metal files count committed, uncompleted buffers with a
  completed handler (iOS only) for the bounded wait. New ctest
  `tests/host_lifecycle`. 5.2 the watch is in `fb_present_sdl.c` (iOS):
  WILL_ENTER_BACKGROUND, DID_ENTER_FOREGROUND, LOW_MEMORY (a `[MEM]
  lowmem` line), TERMINATING (the `[MEM]` exit line, logs flushed); the
  loop presents nothing while suspended and redraws on return.
  `SDL_HINT_AUDIO_CATEGORY=playback` in `xa2_init` (iOS); a call or Siri
  is SDL's own interruption path on the same device. 5.3 on iOS
  `SDL_EVENT_QUIT` does not end the loop (logged once) and `exit(0)` is
  compiled out: the system ends the app. 5.4 `background_gap`: one vblank
  on return, one restart, then 60 a second; both vblank loops print
  `[PACING] vblank schedule restarted N ms behind (SCHED_RESTART)` under
  the pacing trace. 5.6 SDL's view controller hides the status bar only
  for a fullscreen or borderless window, whatever `UIStatusBarHidden` says:
  the iOS window is created `SDL_WINDOW_BORDERLESS`; the iPad screenshots
  show no status bar.
  iPad (akkorokamui, signed, no EVA), hands-free with `devicectl`: launch
  `@attract` with `RECOMP_TRACE=pacing`; `device process openURL
  https://www.apple.com` sends the app to the background (Safari up);
  30 s later `device process launch` (no terminate) brings it back;
  `device capture screenshot` before, away, back and after. Log: `[HOST]
  background: GPU submits gated, 3 hooks done in 0.0 ms`, the APU notes
  the device stopped, one `[PACING] vblank schedule restarted 29512 ms
  behind (SCHED_RESTART)`, `[HOST] foreground after 31.3 s away (resume
  1)`, the APU consuming again, presents and the demo going on, the next
  vblank window 600 in 39513 ms (no burst), no command buffer error.
  Runs in `runs/ipados-ITEM/device/attract-bg30/`. A stage with a pad
  and the audible check are the user's (5.5).
  Mac stock check (toolkit worktree, Metal, `@attract`, 60 s): held
  window, 27/28, demo at 26.4 s, no `[HOST]` or restart lines, the window
  quit still exits 0. `posix_ctest` 204 pass, 0 FAIL (`reset_statics`
  needed rows for the new statics, added).
  5.7 still blocked: after the 05:30 CoreSimulatorService restart the
  booted iPad simulator boots and installs, and Settings does start, but
  `simctl launch` never gets SpringBoard's reply (the bridge waits out its
  300 s retry), and then `get_app_container`, `launch` and `devicectl
  process launch` on the simulator all hang. A second, root-owned
  CoreSimulatorService has been up since 2026-12-02 22:24. `simctl
  spawn` of the app binary runs up to the early window (`4096 MB guest
  window held`, Documents laid out) but UIKit never starts outside
  FrontBoard, so no title code runs. The Simulator build of this branch
  links (`build-ios-sim`, arm64 SDL3 slice) and installs, game files are
  in its container (`5DC98890-...`).
  5.7 done in the second M2 round (2026-12-03) on the **iOS 26.2** iPad
  Pro 11-inch (M5) simulator `F758832E-...`: there `simctl launch` answers
  (Settings in under a second), while the 26.3 device `D66798A7-...` still
  hangs after a shutdown and reboot. Build `build-ios-sim`
  (`-DCMAKE_OSX_SYSROOT=iphonesimulator`). (a) 4.7, headless CPU
  (`RECOMP_HEADLESS=1 RECOMP_PB_BACKEND=cpu`, `@attract`, dummy audio): no
  window and no `[metal]` line, the demo opened at 27.2 s
  (`runs/ipados-ITEM/sim/headless2/`). (b) 4.8, Metal, windowed:
  CAMetalLayer, letterboxed 4:3 in the portrait window, the demo at 26.4 s
  (`sim/firstrun/02-boot-notice.png`, `sim/metal-bg30/before.png`). (c) the
  lifecycle round in the Simulator (`@attract`, `RECOMP_TRACE=pacing`,
  Settings in front for 30 s, then `simctl launch` without terminate):
  `[HOST] background: GPU submits gated, 3 hooks done in 0.0 ms`, one
  `vblank schedule restarted 29024 ms behind (SCHED_RESTART)`, `[HOST]
  foreground after 31.2 s away (resume 1)`, presents go on, no command
  buffer error (`sim/metal-bg30/`). That is the Simulator half of 5.5.

## 6. M2: controllers and first run (D8)

- [x] 6.1 "Connect a game controller" notice (toolkit), cleared by a pad
  or keyboard
- [x] 6.2 First-run screen when `default.xbe` is missing, rechecked on
  foreground; other hosts keep the fatal error
- [x] 6.3 Simulator: empty `Documents/` shows it; copying the files in and
  returning boots. iPad: a pad paired mid-run reaches port 1
  iPad (user round): the banner showed, the 8BitDo pad turned on mid-run
  came up as `host pad added port=0` and played as player 1.

## 7. M2: guide and device

- [x] 7.1 `docs/ipad.md`: Xcode, `blinx1 setup --ios`, the configure and
  build lines; free (7-day) vs paid (recommended); Developer Mode; copying
  `game_files/` with Files or Finder; saves in `Documents/hdd`; deleting
  the app deletes its data; no DSP audio effects; lldb SIGBUS setting;
  `devicectl` pulls. The README's iPad paragraph (self-build only)
  M2 notes, section 6 and 7.1 (toolkit and blinx `ipados/ITEM`,
  2026-12-03): 6.1 `src/video/ios_notice.{h,m}` (iOS, ARC, in
  `xbox_video`) puts UIKit views over SDL's window: a banner near the
  bottom of the safe area, or a full black screen with centred text. The
  presenter (`fb_present_sdl.c`, iOS) checks four times a second once
  3 s have passed since the title's first host pad read
  (`xbox_InputSdlFirstReadMs`, set in `sdl_get_raw`): no pad open
  (`xbox_InputSdlPadsOpen`, an atomic count kept by `open_device` and
  `close_slot`) and no keyboard the game plays with
  (`xbox_InputKeyboardOn() && SDL_HasKeyboard()`, SDL counting GCKeyboard
  connects) shows "Connect a game controller"; a pad or keyboard clears it.
  Host pads off (a script, `RECOMP_HOST_PAD=0`) means no read and no
  notice. The first decision is logged either way (`[INPUT] notice: ...`,
  `[INPUT] no controller notice: N pad(s), a keyboard`). `tests/
  input_hotplug_sdl` checks the first read and the open count across
  plugs. 6.2 `ios_host.m`: after the window hold and the Documents layout,
  `RECOMP_GAME_FILES` (read with `recomp_env`) + `/default.xbe` missing
  runs `first_run` under `SDL_RunApp` instead of the title: a borderless
  window with the screen (the bundle's display name, the Files and Finder
  routes, the path from `Documents/`), rechecked on
  `DID_ENTER_FOREGROUND` and on a tap, key or pad button, not on a timer
  (Finder copies while the app is in front; a half-copied folder must not
  start). Found, it removes the window and calls the title's entry in the
  same process; the memory timer now starts with the title, and its first
  line repeats the wait (`[IOS] first run: waited N s for ... (k checks)`)
  into the game's log. Other hosts keep the fatal path.
  6.3 Simulator (26.2): with `game_files` moved out of the container, the
  launch shows the screen (`sim/firstrun/03-firstrun.png`); Settings in
  front, the files moved back, `simctl launch` (same pid, no terminate):
  the foreground recheck finds the XBE and the title boots
  (`04-back-boots.png`, the new game log); on the final build the game's
  log has `[IOS] first run: waited 14 s for .../default.xbe (1 checks);
  starting the game` (`sim/firstrun2/`). The Simulator passes a
  `"Gamepad"` and the Mac keyboard through, so the notice is checked on
  the iPad: no pad paired, launched with no script: `[INPUT] no
  controller notice: 0 pad(s), a keyboard` (the iPad reports a hardware
  keyboard); with `RECOMP_KEYBOARD=0`, `[INPUT] notice: connect a game
  controller` and the banner on screen
  (`device/notice3/notice.png`). Pairing a pad mid-run, which clears it,
  is the user's.
  6.1 review fix (toolkit `ipados/ITEM`, 2026-12-03): on iPadOS SDL
  lists a keyboard exactly when `GCKeyboard.coalescedKeyboard` exists
  (SDL 3.4.18 `SDL_uikitevents.m`), so gating on GCKeyboard directly would
  change nothing. A folio folded behind the iPad or a Mac keyboard lent
  through Universal Control is listed too, and the pad-less test iPad
  listed one on every stock launch. A keyboard now counts once it has sent
  a key (`SDL_EVENT_KEY_DOWN` in the presenter's loop). Stock launch on the
  iPad, no script and no `RECOMP_KEYBOARD`: `[INPUT] notice: connect a game
  controller (no pad; keyboard listed, no key yet)` and the banner on
  screen (`device/notice4/notice.png`). A key clearing it (`[INPUT] notice
  cleared: a keyboard key`) is the user's, with the pad check.
  7.1 `docs/ipad.md` and the README's iPad paragraph and docs row. Open
  question settled: documented `cmake` lines only, no `ios` build target
  yet (the follow-up stays).
  Gates: `posix_ctest` 204 pass, 0 FAIL (a first run had
  `memory_layout_posix` fail its early-window cases under the full
  suite's load; alone and in the rerun it passes) and `reset_statics`
  rows for the four new statics; Simulator and signed `iphoneos` builds;
  blinx pytest 160 passed, 2 skipped, ruff clean. Mac stock (worktree
  toolkit, Metal, `@attract`, 60 s): held window, 27/28, demo at 26.7 s,
  no `[IOS]`, `[HOST]` or notice line, exit 0 (`mac/metal2/`).
  7.3 tried: `-DIOS_EVA=ON` with the team fails to sign: xcodebuild has
  "No Accounts", and the team's wildcard profile lacks the Extended
  Virtual Addressing capability. Needs the user (Xcode signed in, the
  capability on a paid team's App ID).
- [x] 7.2 Device checklist on the iPad: attract, a stage with a pad, Home
  and back, a save that survives a relaunch, memory figures in a stage
  User round, 2026-12-03:
  - a stage with the pad, and the in-game menu (View + left stick);
  - Home and back (5.5);
  - a save that loads after a relaunch (`UDATA/4d530013/.../gamedata.dat`,
    6000 bytes);
  - phys_footprint at most 1135 MB, with about 4.2 GB available.
- [x] 7.3 The same with `-DIOS_EVA=ON` (paid team), address space only
  2026-12-03, after the user signed in to Xcode and accepted the updated
  Program License Agreement: the app is signed with
  `com.apple.developer.kernel.extended-virtual-addressing` (automatic
  signing added the capability to the App ID). On the iPad it reaches the
  attract demo at a steady 60 Hz, with the early window adopted and the
  Mach memory entry, as without EVA. `os_proc_available_memory` is the
  same, about 4.3 GB, and phys_footprint is 0.8 to 1.0 GB
  (`runs/ipados-ITEM/eva/device/`). EVA widens the address space and
  does not raise the memory limit; that would be the separate
  increased-memory-limit entitlement, which BLiNX 1 does not need. The
  guide now says EVA is needed only when the window cannot be reserved.
- [x] 7.4 Gates: 4.10 again plus 7.2; review; merge; TASKS.md
  M2 merged as toolkit 96eb1cc9 and blinx dbdfa2f (2026-12-03).

## Follow-ups

- iPhone (2026-12-03): the user ran BLiNX 1 on an iPhone 17 Pro, smooth.
  The 4 GB window was held, and the game used about 0.9 GB of 2.5 GB
  available. The toolkit's `TARGETED_DEVICE_FAMILY` is 1,2 from toolkit
  2b77b041, and the iPhone counts as supported.
- The audio DSP is not supported on iOS (the user, 2026-12-03): the
  dsp56300 crate is JIT-only, and iOS refuses executable memory to a
  self-signed app. The user will fund research on a ported or
  self-written interpreter versus ahead-of-time translation of the GP
  images, as groundwork for Android/arm64 as well
  (`notes/ios-dsp-alternatives/`).
- On a notched iPhone in landscape the borderless window runs under the
  Dynamic Island and the home indicator. The default 4:3 pillarbox keeps
  the picture clear; a widescreen option would need the safe area.
- BLiNX 2 and the other games on iPad, on the same toolkit layer.
- Touch controls, after the input-selection spike.
- Drop the stale OpenSSL link on macOS and Linux.
- An `[ios]` table in `game.toml` and an `ios` build target in the CLI.
- D6 needs no D3D11 mirror.
