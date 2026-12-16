#!/usr/bin/env python3
#MISE description="Show the desktop apps of mise.toml in the Dock and Launchpad, the Start menu or the app list, and remove the entries of apps no longer installed"
# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HOME = Path.home()


@dataclass(frozen=True)
class Linux:
    desktop_id: str
    exec: str
    icon: str
    categories: str
    wm_class: str = ""


@dataclass(frozen=True)
class App:
    name: str
    tool: str
    macos: str
    windows: str
    linux: Linux


APPS = [
    App(
        name="VSCodium",
        tool="vscodium",
        macos="VSCodium.app",
        windows="VSCodium.exe",
        linux=Linux(
            desktop_id="codium",
            exec="bin/codium",
            icon="resources/app/resources/linux/code.png",
            categories="Development;IDE;TextEditor;",
            wm_class="VSCodium",
        ),
    ),
    App(
        name="Qt Creator",
        tool="qt-creator",
        macos="Qt Creator.app",
        windows="bin/qtcreator.exe",
        linux=Linux(
            desktop_id="org.qt-project.qtcreator",
            exec="bin/qtcreator",
            icon="share/icons/hicolor/512x512/apps/QtProject-qtcreator.png",
            categories="Development;IDE;Qt;",
        ),
    ),
]

MARK = "X-Mise-Tool"


def note(text: str) -> None:
    print(f"apps: {text}")


def installed_tools() -> dict[str, Path]:
    result = subprocess.run(
        ["mise", "ls", "--global", "--json"],
        cwd=HOME,
        capture_output=True,
        text=True,
        check=True,
    )
    # On Windows mise may keep a version in i\<name>-<hash>, beside only `latest`.
    latest = {}
    for link in (data_dir() / "installs").glob("*/latest"):
        try:
            latest[link.resolve()] = link
        except OSError:
            continue
    tools = {}
    for name, versions in json.loads(result.stdout).items():
        for version in versions:
            if version.get("installed") and version.get("active"):
                folder = Path(version["install_path"])
                tools[name] = latest.get(folder.resolve(), folder)
    return tools


def data_dir() -> Path:
    found = os.environ.get("MISE_DATA_DIR")
    return Path(found) if found else HOME / ".local" / "share" / "mise"


def is_mise_path(path: str) -> bool:
    try:
        return Path(path).resolve().is_relative_to(data_dir().resolve())
    except OSError:
        return False


LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)


def macos_entry(app: App) -> Path:
    return HOME / "Applications" / app.macos


def macos_is_ours(entry: Path) -> bool:
    contents = entry / "Contents"
    return (
        entry.is_dir()
        and not entry.is_symlink()
        and [p.name for p in entry.iterdir()] == ["Contents"]
        and contents.is_symlink()
        and is_mise_path(os.readlink(contents))
    )


def macos_show(app: App, folder: Path) -> bool:
    entry = macos_entry(app)
    target = folder / app.macos / "Contents"
    if not target.is_dir():
        note(f"{app.name}: {target} is missing, so it gets no entry")
        return False
    if entry.exists() or entry.is_symlink():
        if not macos_is_ours(entry):
            note(f"{app.name}: {entry} is not mise's, so it stays as it is")
            return False
        if os.readlink(entry / "Contents") == str(target):
            return False
        (entry / "Contents").unlink()
    else:
        entry.mkdir(parents=True)
    # A real folder whose Contents links into mise, which LaunchServices registers as an app.
    (entry / "Contents").symlink_to(target)
    subprocess.run([LSREGISTER, "-f", str(entry)], check=False)
    note(f"{app.name}: {entry}")
    return True


def macos_remove(app: App) -> bool:
    entry = macos_entry(app)
    if (entry.exists() or entry.is_symlink()) and macos_is_ours(entry):
        subprocess.run([LSREGISTER, "-u", str(entry)], check=False)
        (entry / "Contents").unlink()
        entry.rmdir()
        note(f"{app.name}: removed {entry}")
        return True
    return False


def windows_entry(app: App) -> Path:
    return (
        Path(os.environ["APPDATA"])
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / f"{app.name}.lnk"
    )


def powershell(script: str, env: dict[str, str]) -> str:
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def windows_target(entry: Path) -> str:
    return powershell(
        "(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK).TargetPath",
        {"LNK": str(entry)},
    )


def windows_show(app: App, folder: Path) -> bool:
    entry = windows_entry(app)
    target = folder / app.windows
    if not target.is_file():
        note(f"{app.name}: {target} is missing, so it gets no entry")
        return False
    entry.parent.mkdir(parents=True, exist_ok=True)
    outcome = powershell(
        "$w = New-Object -ComObject WScript.Shell; "
        "if (Test-Path -LiteralPath $env:LNK) { "
        "$cur = $w.CreateShortcut($env:LNK).TargetPath; "
        "if (-not $cur) { Write-Output 'foreign'; exit 0 }; "
        "if ($cur -eq $env:TARGET) { Write-Output 'same'; exit 0 }; "
        "$curPath = [IO.Path]::GetFullPath($cur); "
        "$dataPath = [IO.Path]::GetFullPath($env:DATA_DIR).TrimEnd('\\') + '\\'; "
        "if (-not $curPath.StartsWith($dataPath, [StringComparison]::OrdinalIgnoreCase)) { Write-Output 'foreign'; exit 0 } "
        "}; "
        "$s = $w.CreateShortcut($env:LNK); "
        "$s.TargetPath = $env:TARGET; $s.WorkingDirectory = $env:FOLDER; "
        "$s.IconLocation = $env:TARGET + ',0'; $s.Description = $env:NOTE; $s.Save(); "
        "Write-Output 'written'",
        {
            "LNK": str(entry),
            "TARGET": str(target),
            "FOLDER": str(target.parent),
            "DATA_DIR": str(data_dir().resolve()),
            "NOTE": f"{app.name}, installed by mise as {app.tool}",
        },
    )
    if outcome == "foreign":
        note(f"{app.name}: {entry} is not mise's, so it stays as it is")
        return False
    if outcome == "same":
        return False
    note(f"{app.name}: {entry}")
    return True


def windows_remove(app: App) -> bool:
    entry = windows_entry(app)
    if entry.exists() and is_mise_path(windows_target(entry)):
        entry.unlink()
        note(f"{app.name}: removed {entry}")
        return True
    return False


def linux_entry(app: App) -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(HOME / ".local" / "share")
    return Path(base) / "applications" / f"{app.linux.desktop_id}.desktop"


def linux_is_ours(entry: Path) -> bool:
    try:
        lines = entry.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return any(line.startswith(f"{MARK}=") for line in lines)


def linux_show(app: App, folder: Path) -> bool:
    entry = linux_entry(app)
    program = folder / app.linux.exec
    icon = folder / app.linux.icon
    if not program.is_file():
        note(f"{app.name}: {program} is missing, so it gets no entry")
        return False
    if entry.exists() and not linux_is_ours(entry):
        note(f"{app.name}: {entry} is not mise's, so it stays as it is")
        return False
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={app.name}",
        f'Exec="{program}" %U',
        f"Icon={icon if icon.is_file() else app.linux.desktop_id}",
        f"Categories={app.linux.categories}",
        "Terminal=false",
    ]
    if app.linux.wm_class:
        lines.append(f"StartupWMClass={app.linux.wm_class}")
    lines.append(f"{MARK}={app.tool}")
    text = "\n".join(lines) + "\n"
    if entry.exists() and entry.read_text(encoding="utf-8") == text:
        return False
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(text, encoding="utf-8", newline="\n")
    note(f"{app.name}: {entry}")
    return True


def linux_remove(app: App) -> bool:
    entry = linux_entry(app)
    if entry.exists() and linux_is_ours(entry):
        entry.unlink()
        note(f"{app.name}: removed {entry}")
        return True
    return False


def refresh_linux_menus() -> None:
    tool = shutil.which("update-desktop-database")
    if tool:
        folder = linux_entry(APPS[0]).parent
        subprocess.run([tool, str(folder)], check=False)


def main() -> int:
    if sys.platform == "darwin":
        show, remove = macos_show, macos_remove
    elif sys.platform == "win32":
        show, remove = windows_show, windows_remove
    else:
        show, remove = linux_show, linux_remove
    changed = False
    failed = False
    tools = installed_tools()
    for app in APPS:
        try:
            folder = tools.get(app.tool)
            if folder:
                changed |= show(app, folder)
            else:
                changed |= remove(app)
        except (OSError, RuntimeError) as error:
            note(f"{app.name}: {error}")
            failed = True
    if changed and sys.platform not in ("darwin", "win32"):
        refresh_linux_menus()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
