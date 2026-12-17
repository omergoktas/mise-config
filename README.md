<!-- Copyright © 2026 Ömer Göktaş. Licensed under the MIT License. -->

# mise-config

Ömer's global mise setup: the developer tools and tasks that mise loads in every folder of a developer machine.

- `mise.toml`: the tools, such as git, installed through the `omergoktas/mise-git` plugin from GitHub Desktop's `dugite-native` builds with relocatable launchers on macOS and Linux, gh (with update notifications disabled via `GH_NO_UPDATE_NOTIFIER` and `GH_NO_EXTENSION_UPDATE_NOTIFIER`), Python, whose pip prints no update notice through `PIP_DISABLE_PIP_VERSION_CHECK`, fnox, the formatters and linters, `llvm-tools` (`clangd`, `clang-format` and `clang-tidy`) from `omergoktas/llvm-minimal` on macOS ARM64, Linux and Windows, `winbash` (`omergoktas/mise-winbash`) for native Bash and Unix utilities on Windows, Qt Creator, installed through the `omergoktas/mise-qt-creator` plugin and started as `qtcreator`, Qt documentation (`docs = "all"`), installed into the Qt version's folder through `omergoktas/mise-qt` without installing Qt builds globally, micro, the editor that git, gh and every other program open, through `EDITOR`, and VSCodium, started as `codium`, and the tasks, such as `gh`, `git`, `remote` and `sound`. It holds no secret: a task that needs one runs its program through `fnox exec --only <NAME>`, and the file's `[env]` points fnox at the `fnox` folder. The remote tasks, `remote`, `remote:linux`, `remote:windows`, `remote:kokpit`, `remote:upload` and `remote:download`, which move files and folders, run tssh on `remotes.conf` and work with every host there.
- `winbash/inputrc`: two key bindings for Windows Bash, passed to `omergoktas/mise-winbash` via its `inputrc` option: over SSH with the Turkish Q keyboard layout, Windows hands the shell `i` and `]` as AltGr key presses, which its line editor would read as shortcuts and drop.
- `git/config`: Ömer's own git settings, which git reads in place of `~/.gitconfig`, since `mise.toml`'s `GIT_CONFIG_GLOBAL` names this file: the name and email on commits, `master` as a new repository's branch, an env-only GitHub credential helper that reads `GITHUB_TOKEN` when set (storing nothing), VSCodium as the merge and diff tool, Git LFS, and no global ignore list.
- `fnox/config.toml`: fnox's global file, the tasks' secrets encrypted with age. The age keys that open them lie beside it in `fnox/keys/`, which `.gitignore` leaves out.
- `mise.lock` and `locks/`: the exact download of every tool for macOS, Linux and Windows on AMD64 and ARM64.
- `mise.toml`'s `[bootstrap.packages]`: the basic commands every machine shares, which `mise bootstrap` installs with dnf on Rocky Linux 10, and skips elsewhere.
- `scripts/`: `remote-download.py`, run by the `remote:download` task, and `apps.py`, run by the `apps` task, which gives the desktop apps, VSCodium and Qt Creator, their entry in macOS's `~/Applications` for the Dock and Launchpad, in Windows' Start menu or in Linux's app list, and removes it once the app leaves `mise.toml`. `mise.toml`'s `postinstall` and `postuninstall` hooks run it after every `mise install` and after mise removes a version, such as through `mise uninstall` or `mise prune`.
- The Android SDK: `mise.toml`'s `android-sdk`, from the user's own plugin `omergoktas/mise-android-sdk` in the shared `pool` bundle, with `cmdline-tools;23.0`, `platform-tools`, the emulator and a system image for the machine's CPU where Google ships them.
- `remotes.conf`: the remote machines for tssh, each with a `PasswordCommand`, `fnox get <NAME>`, that tssh runs to read the host's password; a new host needs its block here and its password stored with `fnox set --global <NAME> --provider age`.

## A New Machine

1. Install mise with the scripts of `omergoktas/mise-setup`, which also set `MISE_DATA_DIR` to `~/.local/share/mise`, `MISE_CACHE_DIR` to `~/.cache/mise` and `MISE_SHIMS_DIR` to `~/.local/share/mise/bin`, so mise keeps the same folders everywhere, and make the shell load mise: `curl -fsSL https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.sh | sh` on macOS and Linux, `irm https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.ps1 | iex` in PowerShell on Windows, which also puts mise's shims folder, `%USERPROFILE%\.local\share\mise\bin`, first on the user's `Path`.
2. Copy the whole `~/.config/mise` folder from another machine of yours, or, where a git program is there already, let mise clone this repository, which is public, before the folder exists: `mise bootstrap --adopt omergoktas/mise-config`.
3. Copy the `~/.config/mise/fnox/keys` folder from another machine of yours, if step 2 cloned the repository: the age keys, `age-og.txt`, which opens the secrets and which `mise.toml`'s `FNOX_AGE_KEY_FILE` names, and `age-ci.txt`, CI's. No repository holds the keys; without them, the tasks that need a secret, such as `git` and `gh`, do not run.
4. If step 2 copied the folder instead of running `--adopt`, run `mise bootstrap` in the home folder: it installs the tools (including the Android SDK where Google ships it) and the basic commands on Rocky Linux.

## Keeping It Up to Date

A change to the setup, such as a new tool or a new lock from `mise lock --global`, changes the files here; a secret stored with `fnox set --global <NAME> --provider age` changes `fnox/config.toml`. Commit and push it from this folder, and pull it on every other machine:

```bash
cd ~/.config/mise && mise run git add -A && mise run git commit -m "<what changed>" && mise run git push
cd ~/.config/mise && mise run git pull
```
