## Why

The iPad and iPhone port (archived `2026-12-03-ipados-port`, toolkit
`96eb1cc9` and on, blinx `dbdfa2f`) put a title-agnostic mobile layer in
the toolkit: the 4 GB guest window held before the frameworks start, a
host entry that lays out storage and applies `launch.env`, a lifecycle
gate, a first-run screen, the app icon from the XBE, and touch controls
that already treat Android as "auto on" (`src/input/touch.c:110`). The
user asked (2026-12-03) for the same groundwork on Android arm64, for
BLiNX 1 first, on the toolkit's CPU renderer (`RECOMP_PB_BACKEND=cpu`),
because the test phone cannot run dxvk-native. The user will fund an
OpenGL ES backend afterwards; this change leaves the seam for it and does
not write it.

The test phone is a Motorola Edge 20 Lite (on the Mac's USB): Android 13
(SDK 33), kernel 4.19.191, arm64-v8a, 4 KB pages, Dimensity 720 (2x Cortex-A76 + 6x Cortex-A55), 5.6 GB RAM, Mali-G57
(GLES 3.2, Vulkan 1.1, no BC/S3TC textures; `runs/android-probe/`).

Self-build only, as on iOS: the user builds the APK on their Mac from
their own dump and installs it over adb. Nothing is distributed: no Play
Store, no shared APK.

## What changes

Two milestones. Each squash-merges the three repos together on its gate
(toolkit, CLI, blinx; branch `android/groundwork`).

**M1: it builds.** The toolkit and BLiNX 1 cross-compile for
android-arm64 with the NDK's CMake toolchain, and `blinx1 build android`
makes a signed, installable APK; the Mac build and its ctests stay green.
- **SDK in user space (CLI).** `setup --android` downloads Google's
  command-line tools zip into `~/Library/Android/sdk`, checks its sha256,
  and installs one pinned NDK, platform, build-tools and platform-tools
  with `sdkmanager`. Every version and sha256 lives in the CLI's
  `src/xboxrecomp_cli/android/pins.json`, as `wizard/pins.json` does for
  the wizard. No Gradle: the APK is made with aapt2, javac, d8, zipalign
  and apksigner (design D3).
- **SDL3 for Android (CLI).** The same `setup --android` builds SDL3
  3.4.18 (the `[toolchain] sdl3` pin iOS uses) with the NDK into
  `external/sdl3-android/arm64-v8a/`, as `libSDL3.so` plus SDL's own
  `SDL3.jar` (SDLActivity and friends).
- **The dsp56300 crate for `aarch64-linux-android` (CLI, toolkit).** No
  release archive exists for Android, so `setup --android` builds the
  pinned crate source with a pinned Rust toolchain (rustup, already in
  user space at `~/.rustup`) into a local archive in the release layout,
  and the toolkit's `cmake/dsp56300.cmake` takes it by path and sha256.
  If the crate does not build or its JIT is refused on the device, the
  stub mix plays, one log line says so, and a TASKS follow-up records it
  (D8).
- **Toolkit compiles for Android.** The `IOS` exclusions (epoxy,
  `pkg-config`, `d3d8_gl.c`, the OpenSSL link) extend to `ANDROID`; the
  `__linux__` branches that bionic lacks (`pthread_setaffinity_np`,
  `pthread_getaffinity_np`, `pthread_cancel`) get `__ANDROID__` variants.
  Generated code is unchanged.
- **The Android app layer (toolkit).** `cmake/android_app.cmake`
  (`xboxrecomp_android_app`, the counterpart of `xboxrecomp_ios_app`), the
  manifest template, a 40-line `XbrActivity` over SDL's `SDLActivity`,
  and `src/platform/android_host.c`, the counterpart of `ios_host.m`:
  early window, storage layout, `launch.env`, logs, then the title.
- **BLiNX 1.** `game.toml` gains `android` in `[build] targets` and an
  `[android]` table; `CMakeLists.txt` an `if(ANDROID)` branch; `main.c`
  exports `recomp_title_main` on Android as on iOS;
  `packaging/android/launch.env.default.android`.

**M2: it plays on the phone.** BLiNX 1 reaches the attract demo on the
Moto on the CPU renderer, with touch controls, a working pause in the
background and saves that survive a relaunch and a reinstall.
- **Memory.** The whole-window hold Linux already uses (`__linux__` is
  defined on Android), with RAM in a `memfd_create` file and an
  `ASharedMemory` fallback when the app sandbox refuses it, as the Darwin
  port falls back to Mach memory entries when `shm_open` is refused (D4).
- **Lifecycle.** `host_lifecycle` driven by SDL's Android app events;
  unlike iOS, Android does not freeze the process, so the CPU executor's
  flip and the vblank thread wait at the gate too (D6).
- **Storage, first run, logs, icon, signing** (D5, D7): the app's external
  files directory, reachable with `adb push` and `adb pull`; a first-run
  dialog when the XBE is missing; game logs as files plus a pointer in
  logcat; mipmap and adaptive icons from the XBE; one debug keystore per
  user, outside every repo.
- **Rendering.** `cpu` is the Android default and is presented through
  SDL3's renderer (GLES2 under SDL), letterboxed 4:3, with the touch
  controls and the menu drawn by the overlay on that path. The backend
  selection names which backends a build has, so a future `gles` slots in
  without touching the presenter's other branches (D9).
- **Docs.** blinx `docs/android.md` (the self-build guide, like
  `docs/ipad.md`), the README's Android paragraph, the CLI's commands and
  manifest docs, the toolkit's `docs/reset-statics.md` rows, and
  `cat/docs/env.md` rows for any new key (written by the orchestrator: no
  cat worktree).

## Non-goals

- The OpenGL ES backend (the user funds it next), dxvk on Adreno or Mali,
  a Vulkan backend.
- Build-time asset optimisation, ASTC/ETC2 texture packs.
- Any distribution: Play Store, shared APKs, release signing, an AAB.
- Public pushes or release rounds.
- Other games on Android (they follow on the same layer), Android x86-64,
  32-bit ARM, 16 KB-page devices (D4 refuses them with a clear message).
- Performance work on the CPU renderer beyond recording flips/s and frame
  ms on the phone.

## Impact

- **Toolkit** (`android/groundwork` off `posix-host/portability`
  `f3d3d06a`): `CMakeLists.txt`, `src/{kernel,d3d,platform,video}/CMakeLists.txt`,
  `cmake/dsp56300.cmake`, new `cmake/android_app.cmake` and
  `cmake/android/`, new `src/platform/android_host.c`,
  `src/platform/host_mobile.h`, `src/platform/win32_compat.c`,
  `src/platform/recomp_exe_dir.{c,h}`, `src/platform/pb_backend.{c,h}`,
  `src/video/fb_present_sdl.c`, the CPU executor's flip in
  `src/kernel/nv2a_pb_exec.c`, the vblank loop in
  `src/kernel/kernel_bridge.c`, ctests, `docs/reset-statics.md`, README.
- **CLI** (`android/groundwork` off `main` `7057174`): new
  `src/xboxrecomp_cli/android/` (`pins.json`, `sdk.py`, `sdl3.py`,
  `dsp.py`, `apk.py`, `adb.py`), `setup.py`, `build.py`, `main.py`,
  `package/icon.py` (`make_android_icons`), tests, `docs/commands.md`,
  `docs/manifest.md`, CHANGELOG.
- **BLiNX 1** (`android/groundwork` off `main` `9eb0162`): `game.toml`,
  `CMakeLists.txt`, `src/main.c`, `packaging/android/`, `.gitignore`,
  `docs/android.md`, `docs/env.md` Android notes, README.
- **Hosts.** macOS, Windows, Linux and iOS compile the same code as
  before: every new branch is `__ANDROID__` or `if(ANDROID)`, except the
  shared helpers (`host_mobile.h`, the backend list, `recomp_exe_dir_set`)
  whose desktop behaviour the ctests pin.
- **Mac disk.** The SDK, NDK, build-tools and SDL3 build take about 4 GB in
  `~/Library/Android/sdk` and the game tree; the APK build tree about
  2 GB. About 58 GB is free; the 40 GB floor holds.
- **Legal.** No APK, game file, frame or save is committed or published.
  The keystore lives in `~/.android/`, outside every repo.
