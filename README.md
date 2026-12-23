<!-- Copyright © 2026 Ömer Göktaş. Licensed under the MIT License. -->

# mise-config

Ömer's global [mise](https://mise.jdx.dev) setup: the developer tools and tasks that mise loads in every folder of a developer machine, on macOS, Linux and Windows.

- `mise.toml`: the tools, settings and tasks, and the wrapper that gives `gh` its GitHub login. `mise tasks` lists the tasks, such as `remote`.
- `mise.lock` and `locks/`: the exact download of every tool for each system, on AMD64 and ARM64.
- `scripts/`: the Python scripts behind the `remote:download` task and behind the entries that VSCodium and Qt Creator get in the Dock and Launchpad, the Start menu or Linux's app list.
- `git/config`: Ömer's git settings, which git reads in place of `~/.gitconfig`. git's GitHub login comes from fnox through them.
- `winbash/inputrc`: two key bindings for bash on Windows, where the Turkish keyboard's `i` and `]` would otherwise be lost over SSH.
- `fnox/`: the secrets, kept by [fnox](https://fnox.jdx.dev) and encrypted with [age](https://age-encryption.org), one file each in `fnox/secrets/`. The keys that open them are in `fnox/keys/`, which no repository holds.
- `remotes.conf`: the remote machines for tssh, which asks fnox for each one's password.

## A New Machine

1. Install mise with [mise-setup](https://github.com/omergoktas/mise-setup), which also makes the shells find it:

   ```sh
   curl -fsSL https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.sh | sh
   ```

   In PowerShell on Windows:

   ```powershell
   irm https://raw.githubusercontent.com/omergoktas/mise-setup/master/setup.ps1 | iex
   ```

2. Copy the whole `~/.config/mise` folder from another machine of yours, and run `mise bootstrap` in the home folder. It installs the tools and, on Rocky Linux 10, the basic commands. Where git is there already, `mise bootstrap --adopt omergoktas/mise-config` does both from this repository instead.
3. After `--adopt`, copy `~/.config/mise/fnox/keys` from another machine of yours. Without the keys, git and gh have no GitHub login, and the tasks that need a secret, such as `remote`, do not work.

## Changing It

- **A tool:** change `mise.toml`, then run `mise lock --global` in the home folder.
- **A secret:** run `fnox set --global <NAME> --source secrets/<name>.age`, the file in lowercase with dashes, in this folder, and never in a project's: there fnox encrypts it to the project's keys.
- **A host:** add its block to `remotes.conf` and store its password as a secret.

Then commit and push from this folder, and pull on every other machine:

```bash
cd ~/.config/mise && git add -A && git commit -m "<what changed>" && git push
```

```bash
cd ~/.config/mise && git pull
```
