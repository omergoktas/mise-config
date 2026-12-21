# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
from pathlib import Path

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)


def macos_entry(entry: Path) -> None:
    if entry.exists():
        subprocess.run([LSREGISTER, "-u", entry], check=False)
        shutil.rmtree(entry)


def windows_open_with(handler: str) -> None:
    classes = r"HKCU\Software\Classes"
    for key in ([rf"{classes}\*\OpenWithProgids", "/v", handler], [rf"{classes}\{handler}"]):
        subprocess.run(["reg", "delete", *key, "/f"], capture_output=True, check=False)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove the entry that app-install.py gave the version of a desktop app that mise has "
        "just removed. An app's postuninstall runs it."
    )
    parser.add_argument("name", help="the app's name")
    args = parser.parse_args()

    tool, version = os.environ["MISE_TOOL_NAME"], os.environ["MISE_TOOL_VERSION"]
    label = f"{args.name} {version}"
    if sys.platform == "darwin":
        macos_entry(Path.home() / "Applications" / f"{label}.app")
    elif sys.platform == "win32":
        menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        (menu / f"{label}.lnk").unlink(missing_ok=True)
        windows_open_with(f"mise.{tool}.{version}")
    else:
        entry = Path.home() / ".local" / "share" / "applications" / f"{tool}-{version}.desktop"
        entry.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
