# Copyright © 2026 Ömer Göktaş. Licensed under the MIT License.

import contextlib
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

# Workaround: tssh lets tsz download only in a terminal, so the host's python3 sends a tar stream.
PACK = """import os, sys, tarfile
try:
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as archive:
        for path in sys.argv[1:]:
            archive.add(path, arcname=os.path.basename(os.path.normpath(path)))
except OSError as error:
    sys.exit(str(error))
"""


def main() -> int:
    host = os.environ.get("usage_host", "")
    folder = Path(os.environ.get("usage_folder", "")).expanduser()
    paths = shlex.split(os.environ.get("usage_paths", ""))
    if not host or not paths:
        sys.exit("Run this as `mise run remote:download <host> <folder> <paths>...`.")
    tssh = shutil.which("tssh")
    if not tssh:
        sys.exit("tssh is not on PATH; run this as `mise run remote:download`.")
    config = Path(__file__).resolve().parents[1] / "remotes.conf"
    folder.mkdir(parents=True, exist_ok=True)
    command = " ".join(shlex.quote(part) for part in ("python3", "-c", PACK, *paths))
    names = []
    complete = False
    with (
        subprocess.Popen([tssh, "-F", str(config), host, command], stdout=subprocess.PIPE) as process,
        contextlib.suppress(tarfile.ReadError),
        tarfile.open(fileobj=process.stdout, mode="r|") as archive,
    ):
        for member in archive:
            archive.extract(member, folder, filter="data")
            if "/" not in member.name:
                names.append(member.name)
        complete = True
    if process.returncode != 0 or not complete:
        sys.exit(f"The download from {host} failed with exit code {process.returncode}; see the output above.")
    print(f"Downloaded {', '.join(names)} from {host} into {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
