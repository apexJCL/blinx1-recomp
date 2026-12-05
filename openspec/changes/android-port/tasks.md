Branches `android/groundwork`: toolkit off `posix-host/portability`
`f3d3d06a`, blinx off `main` `9eb0162`, the CLI off `main` `7057174`.
Worktrees `wt/android/{xboxrecomp,blinx,xboxrecomp-cli}`. Mac builds run
under `lockf -t 3600 ~/.recomp-mac.lock` with
`DEVELOPER_DIR=/Library/Developer/CommandLineTools`; `df -h /` before
anything that writes more than 1 GB (the Mac keeps 40 GB free). No sound
on the Mac (`SDL_AUDIODRIVER=dummy`). Device runs use the test phone over adb
(`ANDROID_SERIAL`); runs, logs and screenshots go to `runs/android-port/`,
never into a repo. Commits follow the workspace's identity rules; the CLI's
author and committer are both its public noreply identity.

Gates follow the 2026-12-02 merge rule: build on the Mac, targeted
ctests, BLiNX 1 runs that exercise the change, `uv run pytest scripts` and
ruff when blinx changes, the CLI's pytest and ruff when it changes; no
build-all and no goldens per merge (the round sweeps the other games and
OSes). Every merge gets a review.

## 0. Prerequisites (recorded)

- [x] 0.1 The iOS mobile layer is merged: whole-window hold on POSIX,
  early reservation, `launch_env`, `host_lifecycle`, first run, icon from
  the XBE, touch controls with Android as `auto` on (toolkit `f3d3d06a`)
- [x] 0.2 The phone: Android 13 (SDK 33), kernel 4.19.191, arm64-v8a,
  4 KB pages, Mali-G57 (`runs/android-probe/`, `adb shell`)
- [x] 0.3 On the Mac: rustup in `~/.rustup` (1.99.1, no Android target),
  OpenJDK 27 and `openjdk@25` from Homebrew, no Android SDK, 58 GB free

## 1. M1 CLI: SDK, NDK and pins (D2)

- [x] 1.1 `src/xboxrecomp_cli/android/pins.json`: cmdline-tools (build,
  url, sha256, size), NDK `30.0.16248370`, platform (SDL 3.4.18's
  `compileSdk`), build-tools, platform-tools, min/target SDK 30/33, Rust
  `1.99.1` + `aarch64-linux-android`, dsp56300 1.0.0 source tarball,
  Java range; a pytest for its shape and https urls
- [x] 1.2 `android/sdk.py`: download and check the cmdline-tools zip,
  unpack to `~/Library/Android/sdk/cmdline-tools/<version>/`,
  `sdkmanager --install` the pinned packages, check each
  `source.properties` revision; licences only with
  `--accept-android-sdk-license`; stamps, idempotent; JDK detection (27,
  else `openjdk@25`)
- [x] 1.3 `doctor`: the SDK, NDK, JDK and rustup lines
- [x] 1.4 Run it on the Mac (`df -h /` first): the SDK in place, `sdkmanager
  --list_installed` matches the pins
  - The user accepted `android-sdk-license` only (2026-12-03); `licenses/`
    holds only that one. NDK 30.0.16248370, platforms;android-35 rev 2,
    build-tools 35.0.1, platform-tools 37.0.3, cmdline-tools 24.0. SDL3
    3.4.18 (libSDL3.so and its jar) and the dsp56300 1.0.0 archive for
    aarch64-linux-android built on the Mac. Two CLI fixes on the way
    (7b542b3, 5726930): JAVA_HOME was taken as /usr from the macOS
    /usr/bin/java stub, so SDL's CMake ran the stubs and a stub `java
    -version` spun under CMake; the JDK now comes from
    /usr/libexec/java_home, and SDL's CMake is handed that JDK's java,
    javac, jar and javadoc.
## 2. M1 CLI: SDL3 and the DSP for Android (D3, D8)

- [x] 2.1 `android/sdl3.py`: the `[toolchain] sdl3` tarball from
  `setup-pins.json` (sha256), configure with the NDK toolchain
  (`arm64-v8a`, `android-30`), `SDL_SHARED=ON`, `SDL_STATIC=OFF`,
  `SDL_ANDROID_JAR=ON` with the pinned `android.jar`; install to
  `external/sdl3-android/arm64-v8a/`; stamp as `ios_sdl3`
- [x] 2.2 `android/dsp.py`: rustup target add (toolchain 1.99.1); the
  pinned crate source; `cargo build --release --target
  aarch64-linux-android` with the NDK clang as linker and CC;
  `native-static-libs.txt`; pack the release-layout tarball into
  `third_party/dsp56300/` with its sha256; a failure prints why and
  leaves the DSP off (no error)
- [x] 2.3 `setup --android` runs 1.2, 2.1, 2.2, the icon (4.4) and the
  keystore (4.5), one summary line each
- [x] 2.4 Tests (SDL3 configure line, cargo env, stamps); `docs/commands.md`
  (`setup --android`), CHANGELOG; `uv run pytest tests`, ruff

## 3. M1 toolkit: Android compiles (D1, D4, D9)

- [x] 3.1 `XBOXRECOMP_MOBILE` in CMake; epoxy, `pkg-config`, `d3d8_gl.c`
  and the OpenSSL link off on Android as on iOS
- [x] 3.2 `win32_compat.c` under `__ANDROID__`: affinity through
  `sched_{set,get}affinity(0, ...)`, `TerminateThread` without
  `pthread_cancel` (one line)
- [x] 3.3 `VirtualAlloc`: a fixed request answered at another address is a
  refusal on every non-Apple host, as `MapViewOfFileEx` already treats it;
  a `win32_compat_posix` case
- [x] 3.4 `anon_map_fd` / `CreateFileMappingA`: the `ASharedMemory`
  fallback (no `ftruncate`), `w32_filemap_force_ashmem`,
  `w32_filemap_backing`; layout init's `RAM backing:` line on every POSIX
  host; the 4 KB page-size refusal on Android; Android cases in
  `memory_layout_posix` (compiled everywhere, run on the phone in 6.1)
- [x] 3.5 `cmake/dsp56300.cmake`: the `aarch64-linux-android` triple, by
  `XBOXRECOMP_DSP56300_ARCHIVE` + `XBOXRECOMP_DSP56300_SHA256` only,
  default OFF quietly without them; link libraries from
  `native-static-libs.txt`; `tests/dsp56300_cache` stays green
- [x] 3.6 `pb_backend_built` and the general demotion line; `tests/pb_backend`
  cases; the presenter comment marking where a `gles` window branch goes
- [x] 3.7 `src/platform/host_mobile.h`; `fb_present_sdl.c` guards by
  meaning (D6); render-reset events remake the textures on every host
- [x] 3.8 `recomp_exe_dir_set`; reset-statics rows
- [x] 3.9 Every toolkit target builds for android-arm64 (NDK toolchain,
  SDL3 from 2.1); the Mac build is unchanged; `grep TARGET_OS_IPHONE
  src/video/fb_present_sdl.c` hits only iOS-only pieces
  - One compile fix (toolkit b5ab803e): bionic has no `explicit_bzero`
    and `memset_explicit` is API 34, so `SecureZeroMemory` is a memset
    kept by an empty asm on Android. The two `TARGET_OS_IPHONE` hits
    are `!TARGET_OS_IPHONE` around the macOS-only Spaces pieces.

## 4. M1 toolkit Android layer and BLiNX 1 (D3, D5, D7)

- [x] 4.1 `cmake/android_app.cmake`, `cmake/android/AndroidManifest.xml.in`,
  `strings.xml.in`, `XbrActivity.java` (`xbr.env` extra, `Os.setenv`
  set-if-unset); the `<target>_apk` steps (aapt2, javac `--release 17`,
  d8, `zip -0`, `zipalign -P 16`, apksigner sign and verify)
- [x] 4.2 `src/platform/android_host.c`: `SDL_main`; early window and its
  failure dialog; storage layout; asset copy to `<internal>/app/` and
  `recomp_exe_dir_set`; `launch.env` then the defaults; the four path
  keys; `LOG_KEEP`; `RLIMIT_NOFILE`; `chdir`; logcat lines; the 30 s
  memory line; `recomp_title_main`
- [ ] 4.3 First-run dialog (Check again / Quit, foreground recheck)
  - Check again / Quit is in (an SDL message box); the foreground
    recheck is not: SDL's boxes are modal, so Check again is the recheck.
- [x] 4.4 CLI `package/icon.py` `make_android_icons` (legacy and adaptive
  mipmaps into `build-android-icon/res/`); pytest for sizes and the safe
  zone
- [x] 4.5 CLI keystore: `~/.android/debug.keystore` made with `keytool`
  when missing; never in a repo or worktree; a pytest that the path is
  outside the game tree
- [x] 4.6 CLI `[android]` table (`package`, `label`) with defaults;
  `build android` target (`build-android/`, the NDK toolchain, the D3
  cache variables, `<exe>_apk`); `docs/manifest.md`, `docs/commands.md`;
  tests
- [x] 4.7 blinx `game.toml`: `android` in `[build] targets`; no
  `[android]` table (the defaults); `.gitignore` `build-android*/`,
  `external/sdl3-android/`, `build-android-icon/`
- [x] 4.8 blinx `CMakeLists.txt` `if(ANDROID)`: `add_library(SHARED)` with
  `OUTPUT_NAME main`, no OpenSSL, `xboxrecomp_android_app(... LAUNCH_ENV
  packaging/android/launch.env.default.android CONFIG_DEFAULT
  packaging/config.default.toml ICON_DIR build-android-icon/res)`
- [x] 4.9 blinx `src/main.c`: `recomp_title_main` on Android as on iOS;
  `packaging/android/launch.env.default.android` (`RECOMP_PB_BACKEND=cpu`,
  `RECOMP_KEYBOARD=1`, `LOG_KEEP=10`); `scripts/test_gitignore.py` and
  `test_config_default.py` green
- [x] 4.10 `blinx1 build android` makes `build-android/BLiNX1.apk`;
  `apksigner verify --print-certs` names the debug key; `aapt2 dump
  badging` shows the package, SDKs, label and icon; `unzip -v` shows both
  `.so` stored and 16 KB-aligned
  - 102 MB (libmain.so 91 MB unstripped, libSDL3.so 10.6 MB, both
    stored; `zipalign -c -P 16 4` passes); v3 signature by `CN=Android
    Debug`; `com.example.blinx1`, min 30, target 33, label BLiNX1,
    adaptive icon, `native-code: 'arm64-v8a'`; the dsp56300 crate is
    linked in (`XBOXRECOMP_APU_DSP=ON`). One APK-step fix (toolkit
    6fcc1d9f): the asset list's names were a CMake list, and its
    semicolon split the shell line in two.

## 5. M1 gates and merge

- [x] 5.1 Mac build; `tests/posix_ctest.sh build/posix-ctest` 0 FAIL
  (`memory_layout_posix`, `win32_compat_posix`, `pb_backend`,
  `host_lifecycle`, `launch_env`, `input_touch`, `dsp56300_cache`,
  `reset_statics`)
- [ ] 5.2 BLiNX 1 on the Mac, toolkit worktree, Metal `@attract`, 60 s:
  held window, 27/28 mirrors, demo reached, `RAM backing: shm_open`, no
  `[ANDROID]` line, the window quit exits 0
- [ ] 5.3 4.10 again from a clean `build-android/`; blinx `uv run pytest
  scripts` and ruff; CLI `uv run pytest tests` and ruff
- [ ] 5.4 A first install on the phone as a smoke test: `blinx1 android
  install`, launch with no game files: the first-run dialog (screenshot).
  Not a gate; it de-risks M2
- [ ] 5.5 Review; squash-merge the three (orchestrator); post-merge
  steps

## 6. M2: on the phone (D4 to D9; the device steps in design.md)

- [ ] 6.1 `tests/android_device.sh`: the platform ctests cross-built and
  run over `adb shell` in `/data/local/tmp/xbr-ctest/`, 0 FAIL
- [x] 6.2 CLI `android install|push-files|run|stop|logs|screenshot`
  (`android/adb.py`, the pinned adb, serial rules); tests with a fake
  runner; `docs/commands.md`
- [ ] 6.3 Device step 2: attract on the CPU renderer reached; log lines,
  flips/s, frame ms, PSS and time to demo recorded
- [ ] 6.4 Device step 3: `RECOMP_RASTER_THREADS` 2 and 6; record which
  default serves the phone (a change goes in TASKS, not here)
- [ ] 6.5 Lifecycle (D6): the guest's present and the timer thread's
  vblank loop wait at `xbox_HostGate` on Android; `host_lifecycle` ctest
  case for a parked thread; Back opens the menu; device step 5 passes
- [ ] 6.6 Touch: device step 6; the pad hides when a Bluetooth pad
  connects (the user pairs one if at hand; else TASKS)
- [ ] 6.7 Saves: device step 7
- [ ] 6.8 First run: device step 8
- [ ] 6.9 DSP: device step 9; on failure the stub fallback, the
  `launch.env.default.android` line and the TASKS follow-up (D8)
- [ ] 6.10 RAM cache: PSS with and without `RECOMP_STORAGE_RAM_CACHE`;
  settle D5's open question

## 7. M2: docs

- [ ] 7.1 blinx `docs/android.md`: self-build only, never distributed;
  what you need (a Mac, the phone with USB debugging, adb); `blinx1 setup
  --android` and the licence; `build android`; `android install` and
  `push-files` (and the plain `adb` lines); where saves, config and logs
  live; `install -r` keeps them, uninstall deletes them; the CPU renderer
  caveat (slow until the GLES backend); touch controls and pads; the DSP
  state; what has been checked (the Moto Edge 20 Lite)
  - Written; "what has been checked" waits on the first device run.
- [x] 7.2 blinx README Android paragraph; `docs/env.md` Android notes
  (path keys, `RECOMP_PB_BACKEND` default, the `xbr.env` intent extra)
- [x] 7.3 Toolkit README and `docs/` where the iOS port documented itself:
  the Android layer, `xboxrecomp_android_app`, the GLES seam;
  `docs/reset-statics.md` rows for every new static
- [x] 7.4 For the orchestrator: `cat/docs/env.md` rows for any new
  `recomp_env` key (none planned), listed in the report

## 8. M2 gates and merge

- [ ] 8.1 5.1 to 5.3 again; 6.1 to 6.9 pass or have their recorded
  fallback
- [ ] 8.2 Review; merge the three; `cat/TASKS.md` (orchestrator)

## Follow-ups (expected)

- The OpenGL ES backend behind `XBOXRECOMP_PB_GLES` (the user funds it).
- 16 KB-page devices.
- Remove the pointer-tagging opt-out once host-to-guest pointer math is
  audited.
- TLS model for `libmain.so` if profiling shows the descriptors.
- The controller banner on Android when touch controls are off.
- Other games on Android on the same layer; a Linux or Windows host for
  `setup --android`.
- ~~`"android"` back in `[build] targets` with the `[cli]` pin move to a
  CLI release that has the android target~~: done in round 28 (CLI
  v0.27.0, toolkit blinx2-v0.17.4), with `android` in
  `[package]` and `[wizard] targets` too.
- `RECOMP_GUEST_CPUS=one` picks the lowest-numbered CPU, an A55 little
  core on the test phone: pick a big core on Android (or leave it unset,
  as BLiNX 1 does).
- Pin the SDK packages (NDK, platform, build-tools, platform-tools) by the
  repository index's sha1 as well as their revision, if sdkmanager's own
  check against the live index is not enough.
