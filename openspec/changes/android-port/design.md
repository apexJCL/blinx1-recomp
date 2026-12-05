## Context

The model is the finished iPad/iPhone port (blinx
`openspec/changes/archive/2026-12-03-ipados-port/`; toolkit `ec025fe2`
M1a, `a24d0106` M1b, `96eb1cc9` M2, then `7c1c4526` iPhone, `6a6d72f8`
icon, `f3d3d06a` touch; CLI `4713c4d` and `f05805f`). Line numbers are
from toolkit `f3d3d06a`, CLI `7057174` and blinx `9eb0162`, the bases of
`android/groundwork`.

### What the iOS port left that Android reuses

| Piece | Where | On Android |
|---|---|---|
| Whole 4 GB window held on POSIX | `xbox_memory_layout.c:4124` (`__linux__ \|\| __APPLE__` → `whole_window = 1`) | Already on: bionic defines `__linux__` |
| Early reservation and adoption | `xbox_MemoryReserveWindowEarly` (`:3962`), any POSIX host | Called first by `android_host.c` |
| Method log line | `:4207` (`guest window reservation: ...`) | As is; plus a `RAM backing:` line like Darwin's `:4212` |
| File mappings | `anon_map_fd` (`win32_compat.c:2242`): `shm_open` on Apple, `memfd_create` elsewhere; Mach fallback on iOS (`:2262-2305`) | `memfd_create`, `ASharedMemory` fallback (D4) |
| arm64 MMIO trap decoder | `mmio_decode_a64.h:46` (`__linux__`: `uc_mcontext.pc/regs/sp/__reserved`) | bionic's arm64 `ucontext_t` has the same `struct sigcontext` |
| `launch.env` parser and log rotation | `launch_env.{c,h}` (POSIX, in `platform`) | As is |
| Lifecycle gate and hooks | `host_lifecycle.{c,h}` (POSIX, in `platform`); audio hook `apu_sdl.c:74`; watch `fb_present_sdl.c:1149` under `TARGET_OS_IPHONE` | Same watch under a shared mobile guard; more gate points (D6) |
| Window-close `exit(0)` out, quit ignored | `fb_present_sdl.c:1435`, `:1821` (`TARGET_OS_IPHONE`) | Not the same: Android leaves the process alive after onDestroy, so QUIT and TERMINATING flush the logs and `_exit`, and every return from `SDL_main` exits (review, 2026-12-03) |
| Touch controls | `touch.c:110`, `touch_sdl.c:30` already `\|\| __ANDROID__`; `tests/input_touch` has the Android case | Drawn on the SDL renderer path (D9) |
| First-run screen, notices | `ios_host.m` `first_run`, `ios_notice.m` (UIKit views) | No UIKit: an SDL message box (D7) |
| Backend choice | `pb_backend.c`: `RECOMP_PB_BACKEND`, else `d3d11` in the dxvk build, else `cpu` | Default already `cpu`; the list of built backends is the GLES seam (D9) |
| Raster threads | `RECOMP_RASTER_THREADS`, default cores − 4 (`recomp_env.h:197`) | 4 on the Moto; measured 2/4/6 in M2 |
| CMake exclusions | `src/d3d/CMakeLists.txt:64` (`NOT IOS`: epoxy, `d3d8_gl.c`), `src/kernel/CMakeLists.txt:176` (`IOS`: no OpenSSL) | Extended to `ANDROID` |
| SDL3 source pin | `[toolchain] sdl3 = "3.4.18"`, `config/setup-pins.json`; CLI `ios_sdl3.py` | The same tarball, built by `android/sdl3.py` |
| Icon from the XBE | CLI `package/icon.py` (`title_image_bytes`, `resize`, `make_ios_icon`) | `make_android_icons` (D7) |

### Facts on the phone and bionic

| Fact | Source |
|---|---|
| Kernel 4.19.191: `MAP_FIXED_NOREPLACE` (4.17+) and `memfd_create` (3.17+) exist | `adb shell uname -r` |
| SDK 33, 4 KB pages, arm64-v8a | `getprop`, `getconf PAGESIZE` |
| bionic has `memfd_create` from API 30, `ASharedMemory_create` from 26, ELF TLS from 29 (below 29 the NDK uses emutls); no `pthread_setaffinity_np`, `pthread_getaffinity_np`, `pthread_cancel`, `shm_open` | NDK headers |
| Android 11+ tags heap pointers (TBI) for apps targeting API 30+ | Android docs; opt-out `android:allowNativeHeapPointerTagging="false"` |
| ART chains native `SIGSEGV`/`SIGBUS` handlers behind its own (libsigchain) | ART |
| An Android app is not frozen when it leaves the screen, until the cached-app freezer takes it (Android 12+) | Android |
| `/proc/self/exe` is `app_process64`; native libraries sit in a read-only directory | Android |
| `__ANDROID__` toolkit uses so far: only touch | `grep` |
| Toolkit `pthread_cancel` (`win32_compat.c:1364`, `TerminateThread`), affinity (`:1193`, `:1219`, `:1395`) | `grep` |
| Rust: `~/.rustup` holds `stable` and `1.99.1` for aarch64-apple-darwin; no Android target yet; not on `PATH` | `rustup show` |
| JDK: Homebrew OpenJDK 27 on `PATH`, `openjdk@25` also installed | `java -version`, `brew` |
| NDK LTS r30 `30.0.16248370` (2026-12-03) | developer.android.com/ndk/downloads |
| Mac disk 58 GB free | `df -h /` |

User decisions (2026-12-03): Android groundwork on the CPU renderer now,
GLES backend later (funded separately), clean seam for it; shared layer
first; self-build only, never distributed; build on the Mac, targeted
ctests, no build-all and no goldens per merge (2026-12-02); the
orchestrator runs the phone over adb and the user watches.

## Goals / non-goals

- Goals: M1, the toolkit and BLiNX 1 build an installable APK with the Mac
  gates green and no desktop or iOS behaviour change. M2, on the Moto
  BLiNX 1 reaches the attract demo on the CPU renderer, the touch controls
  work, it pauses in the background and resumes, and saves survive a
  relaunch and an `adb install -r`. Every Android piece is game-agnostic:
  a second game needs its `[android]` table, its entry and its
  `launch.env.default.android`.
- Non-goals: see the proposal.

## Decision 1: the Android target in the build

- **Toolchain.** The NDK's `build/cmake/android.toolchain.cmake` with
  `ANDROID_ABI=arm64-v8a`, `ANDROID_PLATFORM=android-30`,
  `ANDROID_STL=none` (the toolkit and the generated code are C and
  Objective-C only; no `.cpp` in `src/`), Ninja, Release. API 30 is the
  floor because of `memfd_create` in libc and native ELF TLS (D4, Risks);
  the phone is 33. `targetSdkVersion` 33, the phone's, so no newer
  behaviour change (edge-to-edge, 16 KB checks) applies untested.
  `compileSdk` is what SDL 3.4.18's `android-project` names (read at pin
  time; expected 35).
- **CMake under `if(ANDROID)`.** A toolkit-wide `XBOXRECOMP_MOBILE`
  (`IOS OR ANDROID`) replaces the bare `IOS` tests for epoxy,
  `pkg-config`, `d3d8_gl.c` and the OpenSSL link
  (`src/d3d/CMakeLists.txt:64`, `src/kernel/CMakeLists.txt:176`), and blinx
  `CMakeLists.txt:40` skips `find_package(OpenSSL)` on Android too. The
  `_GNU_SOURCE` define (`src/platform/CMakeLists.txt:67`) does not apply
  (`CMAKE_SYSTEM_NAME` is `Android`); bionic needs none for the calls the
  toolkit makes. `librashader` and dxvk-native stay off (no Android
  archive; the options default OFF).
- **bionic gaps in `win32_compat.c`.** Under `__ANDROID__`: thread
  affinity through `sched_setaffinity(0, ...)` / `sched_getaffinity(0,
  ...)` on the calling thread (the trampoline and `SetThreadAffinityMask`
  on self, which is every caller today; another thread's mask is skipped
  with one line); `TerminateThread` marks the thread exited and does not
  cancel it (bionic has no `pthread_cancel`), with one line naming the
  thread. No caller in BLiNX 1's boot path uses it.
- **The title is a shared library.** SDL's Java side loads `libmain.so`
  and calls its `SDL_main`. The game's `CMakeLists.txt` makes its target
  `add_library(<exe> SHARED ...)` with `OUTPUT_NAME main` on Android,
  `add_executable` elsewhere (a target cannot change kind after it is
  made). Generated code is compiled as is (the NDK compiles PIC by
  default); nothing in `src/recomp/gen/` changes.
- **The APK is a CMake target**, `<exe>_apk`, made by
  `xboxrecomp_android_app` (D3). `blinx1 build android` configures
  `build-android/` and builds it.

*Alternative rejected:* `ndk-build` or a Gradle-driven CMake. The toolkit,
the generated sources and the game already build with CMake, and the iOS
port keeps them there; Gradle would add a second build owner.

## Decision 2: SDK, NDK, JDK and Rust in user space, pinned

- **`setup --android`** (CLI, `android/sdk.py`):
  1. Downloads `commandlinetools-mac-<build>_latest.zip` (arm64 on Apple
     silicon) to a work dir, checks it against the sha256 in
     `android/pins.json` (Google's published value; if the download page
     lists none for that build, the sha256 we record from a first
     download, cross-checked with the SHA-1 in Google's
     `repository2-3.xml`, which the pins file names as its source), and
     unpacks it to `~/Library/Android/sdk/cmdline-tools/<version>/`
     (`ANDROID_SDK_ROOT` or `ANDROID_HOME`; no flag, so every command reads
     the same root).
  2. Runs `sdkmanager --install` for exactly the pinned packages:
     `ndk;30.0.16248370`, `platforms;android-<compileSdk>`,
     `build-tools;<version>`, `platform-tools`. The pins file records each
     package's version; after install the CLI checks each
     `source.properties` `Pkg.Revision` against it.
  3. Licences: `sdkmanager --licenses` needs a yes. The CLI never answers
     for the user: without `--accept-android-sdk-license` it prints the
     licence ids and stops (Open questions).
  Idempotent, with a stamp per package as `ios_sdl3.installed` does;
  `doctor` reports the SDK, NDK and JDK it finds.
- **`pins.json`** (`src/xboxrecomp_cli/android/pins.json`, shipped in the
  package): `cmdline_tools` (`build`, `url`, `sha256`, `size`), `ndk`,
  `platform`, `build_tools`, `platform_tools`, `min_sdk` (30),
  `target_sdk` (33), `rust` (`toolchain` `1.99.1`, `target`
  `aarch64-linux-android`), `dsp56300_src` (`url` of the tag's source
  tarball, `sha256`, `version` 1.0.0), `java` (`min` 17, `max_tested`
  27). Moved by hand, reviewed, as the wizard's go and llvm-mingw pins
  are. A pytest checks its shape and that every url is https.
- **JDK.** The Homebrew OpenJDK 27 on `PATH`, found via `JAVA_HOME` or
  `java -version`; `sdkmanager`, `d8` and `apksigner` need 17 or later.
  `javac --release 17` keeps class files at a version `d8` reads, whatever
  the JDK. If a build-tools jar refuses JDK 27, the CLI takes
  `/opt/homebrew/opt/openjdk@25` and says so; no download.
- **Why no Gradle.** Gradle and the Android Gradle Plugin would download
  some hundreds of MB of their own, pin their own JDK range (AGP lags new
  JDKs, and 27 is newer than any AGP release tests), and own a second
  build graph for an APK whose Java is SDL's jar plus one class. The four
  build-tools steps (D3) are a dozen commands and every input is pinned.
- **Rust** (`android/dsp.py`): `~/.cargo/bin/rustup` (already installed,
  user space) runs `toolchain install 1.99.1` (present) and `target add
  aarch64-linux-android --toolchain 1.99.1`; no system install, nothing on
  `PATH` changes. Missing rustup: the CLI says how to install it
  (`rustup-init` from rustup.rs, user space) and builds without the DSP.

## Decision 3: the APK pipeline

`cmake/android_app.cmake` (toolkit):
`xboxrecomp_android_app(<target> NAME <label> PACKAGE <id> LAUNCH_ENV
<file> [CONFIG_DEFAULT <file>] [ICON_DIR <dir>] [ASSETS <files...>])`.

- **Library.** Sets `OUTPUT_NAME main`, links `android` and `log`, adds
  `src/platform/android_host.c`, and passes `-Wl,-z,max-page-size=16384`
  (NDK r30's default anyway) so the library loads on any page size the
  loader may see; the runtime still refuses 16 KB pages (D4).
- **Inputs from the CLI** (cache variables, given on the configure line):
  `XBOXRECOMP_ANDROID_SDK`, `XBOXRECOMP_ANDROID_BUILD_TOOLS` (version),
  `XBOXRECOMP_ANDROID_PLATFORM` (`android-NN`), `XBOXRECOMP_ANDROID_SDL3`
  (the SDL3 prefix: `lib/libSDL3.so`, `share/java/SDL3/SDL3-*.jar`),
  `XBOXRECOMP_ANDROID_KEYSTORE` (D7). The function refuses to configure
  without them, naming `<game> setup --android`.
- **Steps of `<target>_apk`** (custom commands, each with its outputs, so
  Ninja reruns only what changed):
  1. `AndroidManifest.xml` from `cmake/android/AndroidManifest.xml.in`:
     package, label, `versionName` from `PROJECT_VERSION`, `versionCode`
     from the cache variable `XBOXRECOMP_ANDROID_VERSION_CODE` (default 1;
     `adb install -r` accepts an equal code, so it never has to move),
     `minSdk` 30, `targetSdk` 33, activity `XbrActivity`
     (`screenOrientation="sensorLandscape"`, `configChanges` that SDL's
     template lists, `launchMode="singleTask"`, the MAIN/LAUNCHER filter),
     `android:hasCode="true"`, `android:extractNativeLibs="false"`,
     `android:allowNativeHeapPointerTagging="false"` (Risks),
     `android:debuggable="true"` (self-build: `run-as`, `ndk-stack`,
     `simpleperf` and the `xbr.env` extra need it; native speed does not
     change), `uses-feature` GLES 2.0, `android.hardware.touchscreen`
     not required, gamepad support (`android.hardware.gamepad` not
     required). No permissions: the external files dir needs none.
  2. `aapt2 compile` the icon resources (D7) and `res/values/strings.xml`;
     `aapt2 link -I android.jar --manifest ... -A <assets> -o base.apk`.
  3. `javac --release 17 -cp android.jar:SDL3.jar` on
     `cmake/android/XbrActivity.java`, then `d8 --release --min-api 30`
     over `SDL3.jar` and that class into `classes.dex`.
  4. Add `classes.dex`, and `lib/arm64-v8a/libmain.so` and `libSDL3.so`
     **stored** (no compression; with `extractNativeLibs=false` the loader
     maps them from the APK), with `zip -0` (`/usr/bin/zip` on the Mac,
     found at configure; `cmake -E tar` cannot store entries).
  5. `zipalign -P 16 -f 4` (16 KB-aligned shared objects), then
     `apksigner sign --ks <keystore> --ks-pass pass:android` and `apksigner
     verify`. Output `build-android/<NAME>.apk`.
- **`XbrActivity`** (`cmake/android/XbrActivity.java`, about 40 lines,
  package `org.xboxrecomp.host`): extends `org.libsdl.app.SDLActivity`.
  In `onCreate`, before `super.onCreate` loads the libraries, it reads
  the intent's `xbr.env` string extra (`KEY=value` lines) and calls
  `android.system.Os.setenv(k, v, false)` for each: the counterpart of
  `devicectl --environment-variables`, which the agents' runs need
  (`RECOMP_INPUT_SCRIPT=@attract`, `RECOMP_TRACE=pacing`). Set-if-unset
  keeps the iOS precedence: the intent, then the player's `launch.env`,
  then the defaults. Native code still reads every key through
  `recomp_env`. Nothing else: SDL's `getLibraries()` default (`SDL3`,
  `main`) is what we ship.
- **Assets.** `launch.env.default`, `config.default.toml` and any
  `ASSETS` (the presets and shader sidecars a title stages beside its
  executable) go into `assets/`, plus `xbr-assets.txt` listing them,
  since the native side cannot enumerate APK assets through SDL.

*Alternative rejected:* a static `libSDL3.a` linked into `libmain.so`.
SDL's `JNI_OnLoad` and its `Java_org_libsdl_app_*` exports would have to
survive the link with `--whole-archive` and a version script; the shared
library is SDL's documented Android layout.

## Decision 4: the 4 GB window on Android

- **Layout.** Nothing new in `xbox_MemoryLayoutInit`: `__linux__` already
  selects the whole-window hold (`:4124`), with every view carved out of
  it through `span_release_for`. `android_host.c` calls
  `xbox_MemoryReserveWindowEarly()` first thing in `SDL_main`, so the
  window is taken before SDL creates its renderer; layout init adopts it
  (`early window adopted`). The address space is 39 bits (512 GB) on the
  phone's kernel, so 4 GB PROT_NONE fits; a failure shows the D7 message
  with `/proc/self/status` `VmSize` and the largest gap from
  `/proc/self/maps`, and runs no guest code. No fallback layout.
- **RAM backing.** `anon_map_fd` keeps `memfd_create` (bionic API 30).
  When it fails (`ENOSYS`, or `EPERM` if a vendor seccomp policy refuses
  it), `CreateFileMappingA` falls back to `ASharedMemory_create(name,
  size)` (libandroid, API 26), whose fd maps `MAP_SHARED` any number of
  times, so mirrors and the tiled aperture still alias RAM. An ashmem
  region has its size fixed at creation, so the fallback skips the
  `ftruncate`. This is the Darwin pattern (`filemap_mach_create` behind
  `w32_filemap_force_mach`): `w32_filemap_force_ashmem(int)` forces it
  for the ctest, and `w32_filemap_backing(HANDLE)` names the backing for
  the log. Layout init then logs `RAM backing: memfd | ASharedMemory` on
  Android (the Darwin line at `:4212` generalised: `shm_open`, Mach
  memory entry, memfd, ASharedMemory).
- **Fixed views.** `MAP_FIXED_NOREPLACE` is in bionic's headers and in the
  phone's kernel. `VirtualAlloc` (`win32_compat.c:1771`) trusts it when the
  macro is defined, but a kernel before 4.17 treats it as a hint and can
  return another address. The check `MapViewOfFileEx` already does
  (`:2396`, a different address is a refusal) is added to `VirtualAlloc`
  for every non-Apple host: harmless on a kernel that honours the flag.
- **Page size.** The guest layout's mirrors and traps assume 4 KB host
  pages. Layout init refuses, with one line, when `sysconf(_SC_PAGESIZE)`
  is not 4096 on Android (16 KB devices exist from Android 15); the Moto
  is 4 KB. A 16 KB layout is out of scope (TASKS follow-up).
- **Signals.** The MMIO trap and the fault handler install with
  `sigaction` as on Linux; ART's libsigchain calls them after its own
  handler declines the fault (not managed code). The decoder's
  `uc_mcontext` fields are bionic's too. M2 checks a trapped MMIO access
  on the device (the APU and AC97 traps fire during boot).
- **Tests.** `tests/memory_layout_posix` and `tests/win32_compat_posix`
  gain Android cases (ashmem forced and not; the page-size refusal as a
  pure function) that compile on every host and run on the phone (below).
  A new `tests/android_device.sh <build-dir>` cross-builds the
  platform-level ctests (`memory_layout_posix`, `win32_compat_posix`,
  `launch_env`, `host_lifecycle`, `input_touch`, `pb_backend`) for
  android-arm64, pushes them to `/data/local/tmp/xbr-ctest/` and runs
  them over `adb shell`; one pass/FAIL line each, as `posix_ctest.sh`
  prints. The shell user's sandbox is not the app's, so the in-app run
  (M2) is the proof for the sandbox; this is the proof for bionic.

## Decision 5: storage, `launch.env` and logs

`src/platform/android_host.c` defines `SDL_main` (exported for SDL's
loader) and, in order, as `ios_host.m` does:
1. `xbox_MemoryReserveWindowEarly()` (D4).
2. Storage. `SDL_GetAndroidExternalStoragePath()` is the app's external
   files dir, `/storage/emulated/0/Android/data/<package>/files`: the
   shell user reaches it, so `adb push` and `adb pull` work without root
   or `run-as`, and no storage permission is needed. Under it:
   `game_files/`, `hdd/` (saves), `config/`, `logs/`. When
   `SDL_GetAndroidExternalStorageState()` says it is not writable (no
   emulated storage mounted), the internal files dir
   (`SDL_GetAndroidInternalStoragePath()`) takes its place, logged.
3. The read-only app files. `/proc/self/exe` names `app_process64`, so
   `recomp_exe_dir()` would point at the system. A new
   `recomp_exe_dir_set(const char *)` (called once, before the first
   `recomp_exe_dir`; a no-op on other hosts' paths) points it at
   `<internal files>/app/`, where the host copies each asset in
   `xbr-assets.txt` from the APK (`SDL_IOFromFile` reads `assets/`) when
   the APK's `versionCode` plus install time differs from the stamp
   there. `config.default.toml` and `launch.env.default` are then "beside
   the executable" as on every host.
4. `config/launch.env`, then `<app>/launch.env.default`, with
   `launch_env_apply` (set-if-unset; the intent's `xbr.env` keys are
   already set and win).
5. The four path keys, set-if-unset: `RECOMP_GAME_FILES`,
   `RECOMP_HDD_DIR`, `RECOMP_CONFIG` (`config/config.toml`),
   `RECOMP_STDIO_LOG` (`logs/game-<stamp>.log`). Then the first
   `recomp_env` read: `LOG_KEEP` and `launch_env_keep_logs`, as on iOS.
6. `RLIMIT_NOFILE` soft limit to min(hard, 10240); `chdir(logs/)`.
7. Logcat. Before the title opens its log, stderr goes nowhere on
   Android, so the host's own lines (`[ANDROID] ...`) go to logcat with
   `__android_log_print` under the tag `xbr` as well as stderr, and the
   last one names the game log's path. The game's log is the file (`adb
   pull` or `adb shell tail -f`); a native crash leaves a tombstone in
   logcat, which `ndk-stack` symbolises against the unstripped
   `libmain.so` in `build-android/`. A 30 s memory line (PSS from
   `/proc/self/statm` and `MemAvailable`) goes to the game log, as iOS
   logs `os_proc_available_memory`.
8. The XBE check (D7), then `recomp_title_main(argc, argv)` on SDL's main
   thread, which opens the window and runs the guest on `guest-main`
   exactly as on Linux.

`packaging/android/launch.env.default.android` (BLiNX 1):
`RECOMP_PB_BACKEND=cpu`, `RECOMP_KEYBOARD=1` (a Bluetooth or USB
keyboard), `LOG_KEEP=10`, comments as the iOS file. The RAM cache
(`RECOMP_STORAGE_RAM_CACHE`) stays at its default; M2 records the PSS
with and without it before deciding (Open questions only if it matters).

New statics (`s_dir` override flag, the host's paths, the logcat flag)
get rows in the toolkit's `docs/reset-statics.md`; `reset_statics` fails
without them.

## Decision 6: lifecycle

- **Shared guard.** `src/platform/host_mobile.h` defines
  `XBOX_HOST_IOS`, `XBOX_HOST_ANDROID` and `XBOX_HOST_MOBILE` (either), so
  `fb_present_sdl.c` says what it means: the lifecycle watch, quit
  ignored, `exit(0)` compiled out and the suspended-frame skip are
  `XBOX_HOST_MOBILE`; the controller notice, `xbox_IosWindowFit` and the
  borderless flag stay `XBOX_HOST_IOS`. Desktop and iOS compile the same
  code as before; `grep TARGET_OS_IPHONE` in that file afterwards hits
  only iOS-only pieces.
- **Events.** SDL3 on Android sends `WILL_ENTER_BACKGROUND` on
  `onPause`, `DID_ENTER_FOREGROUND` on `onResume`, `LOW_MEMORY` on
  `onTrimMemory`, `TERMINATING` on `onDestroy`, from the Java UI thread;
  the event watch runs there, as it runs inside the UIKit callback on iOS.
  `xbox_TouchSdlSuspend` and `xbox_HostSuspend` / `xbox_HostResume` are
  called unchanged. SDL's own `SDL_HINT_ANDROID_BLOCK_ON_PAUSE` (default
  on) also blocks the window loop in its event pump while paused, and
  `..._PAUSEAUDIO` pauses the audio device; the toolkit's audio hook
  pausing it too is harmless.
- **Android does not freeze the guest.** On iOS the system freezes every
  thread; on Android the guest would keep running (and the timer keep
  firing vblanks) until the cached-app freezer takes the process. So on
  `XBOX_HOST_ANDROID` two more threads wait at `xbox_HostGate`: the
  guest's present (`xbox_FramebufferWindowPresent`, `fb_present_sdl.c:218`)
  and the kernel timer thread's vblank loop (`kernel_timer_thread`,
  `kernel_bridge.c:4663`). The guest then stops at its next flip, within
  a frame; other guest threads block on it. On return the schedule
  restarts once (`SCHED_RESTART`, the 100 ms rule), as on iOS. On iOS
  these two gates are not compiled, so iOS behaviour does not change.
  `tests/host_lifecycle` gains a case with a thread parked at the gate
  across Suspend and Resume.
- **GL context.** SDL keeps the EGL context across a pause and remakes
  the surface. If SDL reports `SDL_EVENT_RENDER_DEVICE_RESET` or
  `RENDER_TARGETS_RESET`, the presenter drops and remakes its frame and
  overlay textures and redraws (`dirty = 1`); both are handled on every
  host, which is correct anywhere.
- **Back button.** `SDL_HINT_ANDROID_TRAP_BACK_BUTTON=1`; Back opens or
  closes the toolkit menu, as the touch menu button does, and never ends
  the app. Home and the recents screen are the system's.
- **Being killed.** Android can end a background process; saves are
  written through `write` as on every host, and the RAM cache partition
  is lost as at any exit (the guide says so).

## Decision 7: first run, icon, package id, signing

- **First run.** If `RECOMP_GAME_FILES/default.xbe` is missing,
  `android_host.c` shows an `SDL_ShowMessageBox` (SDL shows an Android
  `AlertDialog`; no font or UIKit needed) before any guest memory work
  beyond the hold: the label, the folder
  (`Android/data/<package>/files/game_files`) and the `adb push` line the
  guide gives, and which file it looks for. Buttons "Check again" and
  "Quit"; Check again reloops, Quit returns. It also rechecks on
  `DID_ENTER_FOREGROUND`. Found, it logs `[ANDROID] first run: waited N s
  ... (k checks)` and starts the title in the same process. The same
  message-box path shows the "could not reserve the 4 GB guest window"
  failure. Other hosts keep their paths. (Android's own Files app cannot
  write to `Android/data/` since Android 11; `adb push` is the route,
  which is fine for a self-build.)
- **Icon.** CLI `package/icon.py` gains `make_android_icons(xbe, out,
  root, force)`, from the same `source_image` and `resize`: legacy
  `mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher.png` at 48, 72, 96,
  144 and 192 px, and an adaptive icon (`mipmap-anydpi-v26/ic_launcher.xml`,
  a black background colour and a foreground at 108, 162, 216, 324 and
  432 px with the art in the centre 66%, the launcher's safe zone). Written
  to `build-android-icon/res/` in the game tree (git-ignored: game art),
  cached by `icon_key` like the iOS icon; `setup --android` writes it,
  `xboxrecomp_android_app(ICON_DIR)` compiles it, and without it the APK
  has the generic gamepad glyph from `generic_icon`.
- **Package id.** `game.toml` `[android]`: `package` (default
  `com.example.<slug>`, as iOS's placeholder bundle id; BLiNX 1 sets none
  and gets `com.example.blinx1`), `label` (default `[package] app`). The
  CLI passes both to CMake; the CLI's `docs/manifest.md` documents them.
- **Signing.** One debug keystore per user at `~/.android/debug.keystore`
  (the standard Android debug location, alias `androiddebugkey`, store
  and key password `android`, made by `keytool -genkeypair` from the JDK
  when missing, `CN=Android Debug,O=Android,C=US`, 10000 days). Never in a
  repo, never in a worktree: one identity across worktrees and games
  means an `adb install -r` from any worktree updates the installed app
  in place, and an update never needs an uninstall, which would delete
  `Android/data/<package>/` with the game files and saves.

## Decision 8: the APU DSP on Android

- The crate's release has no `aarch64-linux-android` archive. `setup
  --android` (`android/dsp.py`) downloads the pinned source tarball
  (`dsp56300_src`, sha256-checked), runs `cargo +1.99.1 build --release
  --target aarch64-linux-android -p <the FFI crate>` with
  `CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER` and `CC_aarch64_linux_android`
  set to the NDK's `aarch64-linux-android30-clang`, records `rustc
  --print native-static-libs` for the target, and packs
  `include/dsp56300.h`, `lib/libdsp56300_emu_ffi.a`, the licences and
  `native-static-libs.txt` into
  `third_party/dsp56300/dsp56300-1.0.0-aarch64-linux-android.tar.gz` in
  the release layout, with its sha256 beside it.
- Toolkit `cmake/dsp56300.cmake`: `_xboxrecomp_dsp56300_triple` returns
  `aarch64-linux-android` for `CMAKE_SYSTEM_NAME` `Android`. That triple
  has no URL and no fixed pin: it needs `XBOXRECOMP_DSP56300_ARCHIVE` and
  a new `XBOXRECOMP_DSP56300_SHA256` (the CLI passes both); without them
  the default is OFF quietly, as iOS. The imported target's link
  libraries on Android come from `native-static-libs.txt` (expected `dl
  log m c`; no `gcc_s`, `rt`, `util` or `pthread`, which bionic folds into
  libc). The release triples are unchanged.
- **JIT on the device.** Android lets an app map anonymous memory
  writable and executable (other emulators' JITs rely on it). M2 checks
  the DSP's first block compiles on the phone (`[APU] dsp56300:` lines and
  the GP running). If the crate does not build, or the JIT's mapping is
  refused at run time, the APU takes the stub as `RECOMP_APU_DSP=0` does,
  with one line saying why, `launch.env.default.android` gets
  `RECOMP_APU_DSP=0` with a comment, and TASKS records the follow-up
  (the tracker item's interpreter research covers Android too).

## Decision 9: the CPU renderer on Android, and the GLES seam

- **Default.** `pb_backend_default()` is already `cpu` off the dxvk
  build; `launch.env.default.android` says so explicitly for the reader.
  `main.c`'s Metal default (`#if defined(__APPLE__)`) does not apply.
- **Present path.** The presenter's SDL renderer branch
  (`fb_present_sdl.c:1318`): on Android SDL3 creates a fullscreen window
  and picks its GLES2 renderer; the frame texture is the streaming XRGB
  texture it already uploads, letterboxed 4:3 by the logical presentation
  (`:997`, `SDL_LOGICAL_PRESENTATION_LETTERBOX`). The 20:9 screen gives
  black pillars, which keep the punch-hole camera off the picture. The
  `[PRESENT] window up: SDL <name> renderer` line records which renderer
  ran. Vsync: `SDL_SetRenderVSync(ren, 1)`; the guest's own pacing stays
  the clock.
- **Overlay and touch.** The armed overlay draws into `s_ovl_tex` on the
  renderer path (`:751`), and `touch_compose` feeds it the touch items
  (`:896`), so the touch controls and the menu draw on Android with no new
  code; SDL's finger events reach `xbox_TouchSdlEvent` with
  `SDL_HINT_TOUCH_MOUSE_EVENTS=0`, which `touch_sdl.c` sets (TASKS: "check
  `auto` and the SDL finger feed there"). The controller banner is
  iOS-only (UIKit); on Android the touch controls are on by `auto`, which
  is what the banner would ask for. A pad connected hides them as on iOS.
- **The seam for GLES.** `pb_backend.{c,h}` gains
  `pb_backend_built(const char *name)`: `cpu` and `null` always, `metal`
  on Apple, `d3d11` on Windows and in the dxvk build, and `gles` only
  under a reserved `XBOXRECOMP_PB_GLES` define that nothing sets yet.
  `pb_backend()` demotes any named backend this binary does not have to
  `cpu` with one line (`[GPU] gles backend not in this build: drawing with
  the CPU rasteriser`), which generalises `pb_backend_demote`'s d3d11 case
  without changing it. The presenter's window creation is already one
  branch per backend (Vulkan window lent to d3d11 at `:1273`, CAMetalLayer
  at `:1293`, SDL renderer at `:1318`); a comment at that point names
  where a `gles` branch lends an `SDL_WINDOW_OPENGL` window and its EGL
  context to the backend, as the Vulkan window is lent to D3D11. No GLES
  code, no CMake option. `tests/pb_backend` (already pure) gains cases
  for the list and the demotion, on every host.
- **Speed.** Recorded, not gated: flips/s and frame ms in attract with
  `RECOMP_RASTER_THREADS` 2, 4 (the default on 8 cores) and 6, and which
  cores the raster threads land on. BLiNX 2 on the Mac's CPU backend runs
  8 to 29 flips/s (TASKS 2026-10-21); the A76 is several times slower, so
  single-digit flips/s are expected and are the GLES backend's case.

## Decision 10: CLI commands

- `<game> setup --android [--accept-android-sdk-license] [--force]`: D2,
  SDL3 (D3 inputs), the DSP archive (D8), the icon (D7), the keystore
  (D7). Each step idempotent with a stamp; one summary line per step.
- `<game> build android`: a new target. `check_build_target` allows it on
  a macOS host only for now (the SDK and NDK pins are for the Mac);
  configures `build-android/` with the NDK toolchain, the stock CMake
  args (`stock_cmake`), the toolkit (`XBOXRECOMP_DIR`) and the D3 cache
  variables, then builds `<exe>_apk`. `build_dir("android")` is
  `build-android`. `[package] targets` does not gain it: there is no
  Android package (no distribution).
- `<game> android install|push-files|run|stop|logs|screenshot`
  (`android/adb.py`, the pinned `platform-tools/adb`, serial from
  `--serial` or `ANDROID_SERIAL`; refuses when two devices are attached
  and none is named):
  - `install`: `adb install -r` the APK (never uninstalls).
  - `push-files`: `adb push` the imported `game_files/` to the app's
    `files/game_files/` (1.1 GB; skipped when the remote file list and
    sizes match).
  - `run [--env K=V ...] [--script @attract]`: `am start -S -n
    <package>/org.xboxrecomp.host.XbrActivity --es xbr.env '<lines>'`,
    then follows the newest game log with `adb shell tail -f` until
    `--seconds` or Ctrl-C.
  - `stop` (`am force-stop`), `logs [--all]` (`adb pull` of
    `files/logs/`, into `runs/` paths the caller gives, never a repo),
    `screenshot OUT` (`adb exec-out screencap -p`).
  Agents use these for M2; the guide documents the plain `adb` lines too.
- Tests: pins shape, `configure_cmd` for SDL3, the cargo env, the
  manifest values (`[android]` defaults), the adb command lines (no device:
  a fake runner), `make_android_icons` sizes and the adaptive layout.
  `uv run pytest tests` and ruff.

## Device test steps (the Moto, over adb)

The orchestrator runs these; the user watches the phone. Runs, logs and
screenshots go to `runs/android-port/`, never a repo. Mac sound stays
off; the phone's own speaker is the user's to turn up or down.

1. `tests/android_device.sh build/android-ctest`: the platform ctests on
   bionic, 0 FAIL.
2. `blinx1 android install`, `push-files`; `run --script @attract
   --env RECOMP_TRACE=pacing --seconds 240`. Pass: `early window adopted`,
   `held window, ... 4096 MB held`, `RAM backing: memfd`, 27 of 28
   mirrors (the iOS count), `[PRESENT] window up: SDL ... renderer`, the
   CPU backend, the demo opened (`wait open demoplay`), no fatal. Record
   flips/s, frame ms, PSS (`dumpsys meminfo <package>`), the time to demo.
3. The same with `--env RECOMP_RASTER_THREADS=2` and `=6`.
4. The ashmem path: `--env` of the debug key that forces it (if one is
   added; otherwise the ctest in step 1 is its proof).
5. Lifecycle: in attract, `adb shell input keyevent HOME`; 30 s later
   `am start` without `-S`. Pass: `[HOST] background`, the guest parked
   (no flips while away), one `SCHED_RESTART`, `[HOST] foreground after
   ~30 s`, the demo goes on, no GL error, audio back. Then the recents
   screen and back; Back opens the menu.
6. Touch: screenshots show the pad over the pillarboxed picture; `adb
   shell input tap` on Start and `input swipe` on the stick move the
   title's menu (or the user taps, watching).
7. Saves: start a game from the title with a pad script or the user's
   taps, let the game write its data (`hdd/.../UDATA/4d530013/...`),
   `stop`, `run`: the data loads. `install` again (`-r`): the files and
   saves are still there.
8. First run: move `game_files/default.xbe` aside with `adb shell mv`,
   launch: the dialog shows (screenshot); move it back, "Check again": the
   title boots.
9. DSP: the `[APU]` lines show the dsp56300 JIT running, or the stub line
   (D8).

## Risks / trade-offs

- **CPU renderer speed.** Expected single-digit flips/s on the Dimensity
  720. M2 asks for the attract demo reached, not for speed; the GLES
  backend is the answer, funded next.
- **TLS in a shared library.** The generated code touches `RECOMP_TLS`
  globals (`g_ebp`, `g_df`, `g_eflags`) constantly, and in `libmain.so`
  they use TLS descriptors rather than the executable's local-exec model.
  minSdk 30 avoids emutls, which would be far slower. If profiling shows
  it, `-ftls-model=local-dynamic` with hidden visibility is the
  follow-up.
- **Pointer tagging.** Android tags malloc pointers' top byte for
  targetSdk 30+; any host pointer turned into a guest offset by
  subtraction would carry the tag. The manifest opts out; a TASKS item
  removes the opt-out once that is audited.
- **ART's signal chain** sits in front of the MMIO trap: each trapped
  access pays ART's check first. Measured in step 2 (the APU trap rate is
  in `RECOMP_TRACE`), acceptable unless it shows in frame time.
- **Vendor seccomp or SELinux** may refuse `memfd_create` or RWX maps:
  the ashmem fallback and the DSP stub cover them.
- **16 KB-page devices** are refused, not supported.
- **Storage speed.** `Android/data/` reads go through the FUSE bypass on
  Android 11+; if game-file reads are slow, the RAM cache helps (D5).
- **Uninstall deletes game files and saves** (`Android/data/<package>`),
  as deleting the iOS app does. The guide says so; `install -r` keeps
  them, and the one keystore makes `-r` always possible.
- **No device CI.** Device runs are manual over adb.

## Migration plan

1. M1: toolkit (D1, D3, D4 code and ctests, D9 seam, D6 guard), CLI (D2,
   D3 inputs, D8 build, D10 `setup` and `build android`), blinx (D1, D5
   defaults). Gates: Mac build, `posix_ctest.sh build/posix-ctest` 0
   FAIL, BLiNX 1 on the Mac stock (Metal `@attract`, held window, 27/28,
   demo reached, no `[ANDROID]` line), the APK builds and `apksigner
   verify` passes, blinx pytest and ruff, CLI pytest and ruff.
   review; squash-merge the three.
2. M2: device steps 1 to 9, lifecycle gates, first run, icon, docs.
   Gates as M1 plus the device steps; review; merge; TASKS.
3. Rollback: each milestone is one squash commit per repo. Everything
   Android is additive; the desktop-visible pieces (the `VirtualAlloc`
   address check, `pb_backend_built`, the render-reset handling,
   `host_mobile.h`) are covered by Mac runs and ctests.

## Open questions

- Accepting the Android SDK licence on the user's behalf: the CLI
  refuses to answer `sdkmanager --licenses` without
  `--accept-android-sdk-license`. The user says whether the orchestrator
  may pass it.
- The RAM cache on the phone (D5): keep the default, or off in
  `launch.env.default.android` if PSS with it nears the low-memory
  killer's line on 5.6 GB. Decided from step 2's figures.
