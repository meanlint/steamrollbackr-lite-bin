# steamrollbackr-lite-bin

Arch Linux AUR package for [SteamRollbackrLite](https://github.com/foodiemonster/SteamRollbackrLite) — a Linux GUI utility to roll back the Steam client to an earlier version and lock or unlock automatic updates.

- **AUR**: https://aur.archlinux.org/packages/steamrollbackr-lite-bin
- **Upstream**: https://github.com/foodiemonster/SteamRollbackrLite

## Installation

```bash
paru -S steamrollbackr-lite-bin
# or
yay -S steamrollbackr-lite-bin
```

## Usage

Launch **SteamRollbackrLite** from your desktop application menu, or run:

```bash
steamrollbackr-lite
```

Before uninstalling, click **Unlock Updates** in the app if you want to re-enable Steam client auto-updates.

## Packaging Notes

- Packages the official `steamrollbackr-lite-linux-x86_64.tar.gz` release binary, desktop entry, and icon.
- Automatically tracked via GitHub Releases, built/verified in an Arch Linux container, and synced to AUR via GitHub Actions.
