#!/usr/bin/env python3
#MISE description="Install the Android emulator, platform-tools and a system image into mise's Android SDK, such as `mise run android-tools`"
#MISE tools={"android-sdk"="23.0"}
# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

"""Gives a developer machine what testing an Android app on it needs, in
mise's own Android SDK, the folder of the android-sdk tool, where a project's
builds find the SDK too: the emulator, platform-tools with adb, and one system
image to start virtual devices from, for this machine's CPU. Once they are
there, mise's android-sdk tool puts `emulator` and `adb` on PATH by itself.

It installs only what is missing, with the android program of Google's
command-line tools, which accepts the licenses itself and asks nothing. On an
ARM64 Linux it does nothing, since Google builds that program, the emulator
and their images for AMD64 Linux alone.

`mise bootstrap` runs it, through the bootstrap task of the global mise file.
"""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

# The image's Android version, the compile SDK of the user's projects.
IMAGE_API = "android-37.0"
IMAGE_KIND = "google_apis"


def main():
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if platform.system() == "Linux" and arm:
        print("Nothing to do on ARM64 Linux: Google builds the Android emulator for AMD64 Linux alone.")
        return 0
    sdk = Path(os.environ.get("ANDROID_HOME", ""))
    android = shutil.which("android")
    if not sdk.is_dir() or not android:
        sys.exit("mise's android-sdk tool is not active here; run this as `mise run android-tools`.")
    abi = "arm64-v8a" if arm else "x86_64"
    parts = {
        "platform-tools": sdk / "platform-tools",
        "emulator": sdk / "emulator",
        f"system-images;{IMAGE_API};{IMAGE_KIND};{abi}": sdk / "system-images" / IMAGE_API / IMAGE_KIND / abi,
    }

    def filled(folder):
        return folder.is_dir() and any(folder.iterdir())

    missing = [package for package, folder in parts.items() if not filled(folder)]
    if not missing:
        print(f"The emulator, platform-tools and the {IMAGE_API} {abi} image are in {sdk}.")
        return 0
    command = [android, "--no-metrics", f"--sdk={sdk}", "sdk", "install", *missing]
    print(f"$ {' '.join(command)}", flush=True)
    if subprocess.run(command, check=False, stdin=subprocess.DEVNULL).returncode != 0:
        sys.exit("android failed; see its output above.")
    still = [package for package in missing if not filled(parts[package])]
    if still:
        sys.exit(f"android did not install {', '.join(still)} into {sdk}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
