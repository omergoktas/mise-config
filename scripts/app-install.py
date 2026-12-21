# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

import argparse
import ctypes
import os
import subprocess
import sys
from pathlib import Path
from uuid import UUID

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)


def macos_entry(entry: Path, bundle: Path) -> None:
    # A real folder whose Contents links into mise, which LaunchServices registers as an app.
    contents = entry / "Contents"
    entry.mkdir(parents=True, exist_ok=True)
    contents.unlink(missing_ok=True)
    contents.symlink_to(bundle / "Contents")
    subprocess.run([LSREGISTER, "-f", entry], check=True)


def windows_shortcut(shortcut: Path, program: Path, app_id: str | None) -> None:
    class PropertyKey(ctypes.Structure):
        _fields_ = [("group", ctypes.c_byte * 16), ("number", ctypes.c_uint32)]

    class PropertyText(ctypes.Structure):
        _fields_ = [("type", ctypes.c_uint64), ("text", ctypes.c_wchar_p), ("unused", ctypes.c_void_p)]

    def guid(text: str) -> ctypes.Array:
        return (ctypes.c_byte * 16).from_buffer_copy(UUID(text).bytes_le)

    # ctypes calls a COM method by its place in the interface's table.
    def call(this: ctypes.c_void_p, place: int, *args) -> None:
        ctypes.WINFUNCTYPE(ctypes.HRESULT, *map(type, args))(place, "")(this, *args)

    def interface(this: ctypes.c_void_p, iid: str) -> ctypes.c_void_p:
        found = ctypes.c_void_p()
        call(this, 0, ctypes.pointer(guid(iid)), ctypes.pointer(found))
        return found

    ole32 = ctypes.oledll.ole32
    ole32.CoInitialize(None)
    link = ctypes.c_void_p()
    ole32.CoCreateInstance(
        ctypes.pointer(guid("00021401-0000-0000-C000-000000000046")),
        None,
        1,
        ctypes.pointer(guid("000214F9-0000-0000-C000-000000000046")),
        ctypes.pointer(link),
    )
    call(link, 20, ctypes.c_wchar_p(str(program)))  # IShellLinkW::SetPath
    call(link, 9, ctypes.c_wchar_p(str(program.parent)))  # IShellLinkW::SetWorkingDirectory
    if app_id:
        store = interface(link, "886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")
        key = PropertyKey(guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), 5)  # System.AppUserModel.ID
        call(store, 6, ctypes.pointer(key), ctypes.pointer(PropertyText(31, app_id)))  # IPropertyStore::SetValue
        call(store, 7)  # IPropertyStore::Commit
    file = interface(link, "0000010B-0000-0000-C000-000000000046")
    call(file, 6, ctypes.c_wchar_p(str(shortcut)), ctypes.c_int(True))  # IPersistFile::Save


def windows_open_with(handler: str, label: str, program: Path) -> None:
    import winreg

    for path, name, value in (
        (handler, "", label),
        (rf"{handler}\DefaultIcon", "", f'"{program}",0'),
        (rf"{handler}\Application", "ApplicationName", label),
        (rf"{handler}\Application", "ApplicationIcon", f'"{program}",0'),
        (rf"{handler}\shell\open\command", "", f'"{program}" "%1"'),
        (r"*\OpenWithProgids", handler, ""),
    ):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{path}") as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def linux_entry(entry: Path, label: str, program: Path, icon: Path, categories: str, wm_class: str) -> None:
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={label}\n"
        f'Exec="{program}" %F\n'
        f"Icon={icon}\n"
        f"Categories={categories}\n"
        f"StartupWMClass={wm_class}\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Give the version of a desktop app that mise has just installed an entry in macOS's "
        "Applications folder, Windows' Start menu and Open with list, or Linux's app list. An app's "
        "postinstall runs it. Paths are relative to the install folder."
    )
    parser.add_argument("name", help="the app's name")
    parser.add_argument("--macos", required=True, help="the app bundle")
    parser.add_argument("--windows", required=True, help="the program")
    parser.add_argument("--windows-app-id", help="the AppUserModelID the app gives its windows, if any")
    parser.add_argument("--linux", required=True, help="the program")
    parser.add_argument("--linux-icon", required=True, help="the icon")
    parser.add_argument("--linux-categories", required=True, help="the menu categories, each ending in ;")
    parser.add_argument("--linux-wm-class", required=True, help="the WM class or app ID of the app's windows")
    args = parser.parse_args()

    tool, version = os.environ["MISE_TOOL_NAME"], os.environ["MISE_TOOL_VERSION"]
    folder = Path(os.environ["MISE_TOOL_INSTALL_PATH"])
    label = f"{args.name} {version}"
    program = folder / {"darwin": args.macos, "win32": args.windows}.get(sys.platform, args.linux)
    try:
        if not program.exists():
            raise FileNotFoundError(f"{program} is missing")
        if sys.platform == "darwin":
            macos_entry(Path.home() / "Applications" / f"{label}.app", program)
        elif sys.platform == "win32":
            menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            windows_shortcut(menu / f"{label}.lnk", program, args.windows_app_id)
            windows_open_with(f"mise.{tool}.{version}", label, program)
        else:
            linux_entry(
                Path.home() / ".local" / "share" / "applications" / f"{tool}-{version}.desktop",
                label,
                program,
                folder / args.linux_icon,
                args.linux_categories,
                args.linux_wm_class,
            )
    except (OSError, subprocess.CalledProcessError) as error:
        # Only reported, since mise takes the whole install back when a postinstall fails.
        print(f"app-install: {label}: {error}", file=sys.stderr)


if __name__ == "__main__":
    main()
