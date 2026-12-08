#!/usr/bin/env python3
#MISE description="Download files or folders from a host of remotes.conf, whose python3 packs them, into a folder here, such as `mise run remote:download linux-box . audit/log.txt audit/logs`"
#MISE dir="{{cwd}}"
#USAGE arg "<host>" help="a host of remotes.conf, such as linux-box, windows-box or kokpit"
#USAGE arg "<folder>" help="the folder here to put them in, made if missing"
#USAGE arg "<paths>..." help="the files or folders on the host, relative to its home folder"
# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

import os
import shlex
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

# Workaround: tssh lets tsz download only in a terminal, so the host's python3 sends a tar stream.
PACK = """import os, sys, tarfile
with tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as archive:
    for path in sys.argv[1:]:
        archive.add(path, arcname=os.path.basename(os.path.normpath(path)))
"""


def main():
    host = os.environ.get("usage_host", "")
    folder = Path(os.environ.get("usage_folder", "")).expanduser()
    paths = shlex.split(os.environ.get("usage_paths", ""))
    if not host or not paths:
        sys.exit("Run this as `mise run remote:download <host> <folder> <paths>...`.")
    tssh = shutil.which("tssh")
    if not tssh:
        sys.exit("tssh is not on PATH; run this as `mise run remote:download`.")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "mise" / "remotes.conf"
    folder.mkdir(parents=True, exist_ok=True)
    command = " ".join(shlex.quote(part) for part in ("python3", "-c", PACK, *paths))
    names = []
    with (subprocess.Popen([tssh, "-F", str(config), host, command], stdout=subprocess.PIPE) as process,
          tarfile.open(fileobj=process.stdout, mode="r|") as archive):
        for member in archive:
            archive.extract(member, folder, filter="data")
            if "/" not in member.name:
                names.append(member.name)
    if process.returncode != 0:
        sys.exit(f"tssh or the host's python3 failed with exit code {process.returncode}; see its output above.")
    print(f"Downloaded {', '.join(names)} from {host} into {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
