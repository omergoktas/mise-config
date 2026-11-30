#!/usr/bin/env python3
#MISE description="Clone your projects that this machine lacks into ~/Projeler and bootstrap them, such as `mise run projects`"
# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

"""Clones each of the user's projects that this machine lacks into
~/Projeler/<name>, with the git task of the global mise file, which logs in to
GitHub with the GH_TOKEN of fnox's global file, so a private repository clones
too, and runs `mise bootstrap` there, which installs the project's own
system packages, such as Rocky Linux's for Yastik's Linux kits, and its tools.

mise bootstrap's own [bootstrap.repos] would clone with whatever git program
the machine has, which has no login for a private repository, so the clone
goes through the git task instead. A project that is there already is left as
it is. `mise bootstrap` runs this, through the bootstrap task of the global
mise file, so the project's bootstrap leaves that task out, or it would run
this again.
"""

import shutil
import subprocess
import sys
from pathlib import Path

PROJECTS = {
    "Yastik": "https://github.com/omergoktas/Yastik.git",
}


def main():
    mise = shutil.which("mise")
    if not mise:
        sys.exit("mise is not on PATH; run this as `mise run projects`.")
    root = Path.home() / "Projeler"
    root.mkdir(exist_ok=True)
    for name, url in PROJECTS.items():
        folder = root / name
        if folder.exists():
            print(f"{folder} is there already.")
            continue
        for command in ([mise, "run", "git", "clone", url, str(folder)],
                        [mise, "-C", str(folder), "bootstrap", "--yes", "--skip", "task"]):
            print(f"$ {' '.join(command)}", flush=True)
            if subprocess.run(command, check=False).returncode != 0:
                sys.exit(f"{' '.join(command[1:4])} failed; see its output above.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
