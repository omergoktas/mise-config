<!-- Copyright © 2026 Ömer Göktaş. Licensed under the MIT License. -->

# mise-config

Ömer's global mise setup: the developer tools and tasks that mise loads in every folder of a developer machine.

- `mise.toml`: the tools, such as git, gh, fnox, the formatters and the linters, and the tasks, such as `gh`, `git`, `remote`, `sound` and `translate`. It holds no secret: a task that needs one runs its program through `fnox exec --only <NAME>`, or, as `translate` does, asks fnox for it in its own env when it runs, and the file's `[env]` points fnox at the `fnox` folder. The remote tasks, `remote`, `remote:linux`, `remote:windows`, `remote:kokpit`, `remote:upload` and `remote:download`, which move files and folders, run tssh on `remotes.conf` and work with every host there.
- `miserc.toml` and `mise.windows.toml`: enables mise's OS-scoped config files (`auto_env = true`) so Windows-only environment variables (`NIU_UPDATE_CHECK` and `NIU_RC_POLICY` for niubash) load only on Windows.
- `fnox/config.toml`: fnox's global file, the tasks' secrets encrypted with age. The age keys that open them lie beside it in `fnox/keys/`, which `.gitignore` leaves out.
- `mise.lock` and `locks/`: the exact download of every tool for macOS, Linux and Windows on AMD64 and ARM64.
- `mise.toml`'s `[bootstrap.packages]`: the basic commands every machine shares, which `mise bootstrap` installs with dnf on Rocky Linux 10, and skips elsewhere.
- `tasks/`: the `android-tools` task, which puts the Android emulator, platform-tools and a system image into mise's Android SDK, and `remote/download.py`, the `remote:download` task; the `bootstrap` task of `mise.toml` runs `android-tools`, last in every `mise bootstrap`.
- `remotes.conf`: the remote machines for tssh, each with a `PasswordCommand`, `fnox get <NAME>`, that tssh runs to read the host's password; a new host needs its block here and its password stored with `fnox set --global <NAME> --provider age`.

## A New Machine

1. Install mise with the scripts of `omergoktas/mise-setup`, which also set `MISE_DATA_DIR` to `~/.local/share/mise`, `MISE_CACHE_DIR` to `~/.cache/mise` and `MISE_SHIMS_DIR` to `~/.local/share/mise/bin`, so mise keeps the same folders everywhere, and make the shell load mise: `curl -fsSL https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.sh | sh` on macOS and Linux, `irm https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.ps1 | iex` in PowerShell on Windows, which also puts mise's shims folder, `%USERPROFILE%\.local\share\mise\bin`, first on the user's `Path`.
2. Copy the whole `~/.config/mise` folder from another machine of yours, or, where a git program is there already, let mise clone this repository, which is public, before the folder exists: `mise bootstrap --adopt omergoktas/mise-config`.
3. Copy the `~/.config/mise/fnox/keys` folder from another machine of yours, if step 2 cloned the repository: the age keys, `age-og.txt`, which opens the secrets and which `mise.toml`'s `FNOX_AGE_KEY_FILE` names, and `age-ci.txt`, CI's. No repository holds the keys; without them, the tasks that need a secret, such as `git` and `gh`, do not run.
4. If step 2 copied the folder instead of running `--adopt`, run `mise bootstrap` in the home folder: it installs the tools, the basic commands on Rocky Linux, and runs the `bootstrap` task (`android-tools`).

## Keeping It Up to Date

A change to the setup, such as a new tool or a new lock from `mise lock --global`, changes the files here; a secret stored with `fnox set --global <NAME> --provider age` changes `fnox/config.toml`. Commit and push it from this folder, and pull it on every other machine:

```bash
cd ~/.config/mise && mise run git add -A && mise run git commit -m "<what changed>" && mise run git push
cd ~/.config/mise && mise run git pull
```
