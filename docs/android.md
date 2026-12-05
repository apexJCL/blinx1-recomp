# BLiNX on an Android phone or tablet (early)

You can build BLiNX: the time sweeper for your own Android device on your
own Windows PC, Mac or Linux PC, and play it there with a game controller. There is no download:
no Play Store and no APK from this project. Each player builds the app
from their own copy of the game, and the app never leaves their devices.

It is early. The Android build draws with OpenGL ES 3 where the device
has it, and otherwise with the CPU renderer, which is much slower. The
sound processor (DSP) runs when setup could build it (see below);
otherwise a simpler mix plays.

## What you need

- A Windows PC (x86_64), a Linux PC (x86_64) or a Mac with Apple silicon
  (and the Command Line Tools). Nothing else: setup downloads the Android
  SDK and NDK, a JDK when the computer has none from 17 to 27, and Rust
  for the game's sound processor, each pinned by checksum. The first
  build downloads about 2 GB and needs about 6 GB more disk.
- An arm64 device on Android 11 or later with 4 KB memory pages (most
  devices today). The game reserves 4 GB of address space when it starts;
  if the device cannot give it, the app says so and closes.
- USB debugging on (Settings > About > tap Build number seven times, then
  Developer options > USB debugging) and a USB cable.
- A game controller paired with the device is best. The on-screen touch
  controls show while no controller is connected and no keyboard is in
  use; they hide the moment a pad connects and come back when it
  disconnects. A Bluetooth keyboard works as player 1. Back opens the
  game menu.
- Your copy of the game, checked and imported as in
  [playing.md](playing.md#build-the-game).

## With the build wizard

Pick "Android phone or tablet" on the Platforms page, tick "I accept the
Android SDK License Agreement" on Review, and build. When it is done, the
last page has an "Install on your phone" card: plug the phone in, tap
"Look for my phone", then "Install and copy the game". The steps below
are the same build on the command line.

## Build

```sh
./blinx1 setup --android --accept-android-sdk-license
./blinx1 build android
```

The first line installs Google's Android SDK and NDK (in
`ANDROID_SDK_ROOT`, else `%LOCALAPPDATA%\Android\Sdk` on Windows,
`~/Library/Android/sdk` on a Mac, `~/Android/Sdk` on Linux) at the
versions this project pins, and builds SDL3,
the sound processor, the launcher icon and a debug signing key
(`~/.android/debug.keystore`). On Windows, run `blinx1.cmd` for
`./blinx1`. `--accept-android-sdk-license` accepts
Google's SDK licence; leave it out to read the licence first (setup prints
the command). The second line makes `build-android/BLiNX1.apk`.

## Install and copy the game files

```sh
./blinx1 android install
./blinx1 android push-files
./blinx1 android run
```

On Windows, adb may need the phone maker's USB driver before the phone
shows up (`./blinx1 android devices` lists what adb sees). Unlock the
phone, tick "Always allow from this computer" and tap Allow when it asks
"Allow USB debugging?": without the tick the phone asks again after adb
restarts.

`push-files` copies `game_files/` (about 1 GB) to
`Android/data/com.example.blinx1/files/game_files/` on the device. If the
app starts before the files are there, it shows the command to run and
waits. Saves, settings and logs stay in the same `files` folder. Updating
the app (`android install` again) keeps them; uninstalling it deletes them.

## Settings

`files/config/launch.env` takes `KEY=value` lines, as on the other platforms
([env.md](env.md)); push it with
`adb push launch.env /sdcard/Android/data/com.example.blinx1/files/config/`.
`./blinx1 android run --env KEY=value` sets a key for one run. It passes
the keys in the launch intent, and the app takes only `RECOMP_*`,
`XBOXRECOMP_*`, `SDL_*` and `LOG_KEEP` keys from it, and only because the
self-built app is debuggable; it drops any other key with a log line.

`RECOMP_GUEST_CPUS=one` pins the game to the lowest-numbered CPU, which on
many phones is a slow little core: leave it unset there.

## Logs and screenshots

```sh
./blinx1 android logs runs/android-logs
./blinx1 android screenshot shot.png
adb logcat -s xbr SDL
```
