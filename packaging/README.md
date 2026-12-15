# Installer packages

**English** · [Türkçe](README.tr.md)

One command builds AI IQ 300's installers from the clean release (`docs/make_clean_zip.py`: no chats, keys or user data):

```
python packaging/build.py            # every package this computer can build
python packaging/build.py windows    # or: linux, macos
```

The packages go to `packages/` (never part of the release zip). Every installer copies the app and then opens the same setup wizard as `install.bat` / `install.sh` (`installer.py --wizard`): Python 3.12, Git, Node.js and the modules you pick are installed there, with real download progress, speed and time left.

| Package | Built with | Built on | Installs to |
|---|---|---|---|
| `AI-IQ-300-Setup-<v>.exe` | Inno Setup 6 (`winget install JRSoftware.InnoSetup`) | Windows | `%LOCALAPPDATA%\Programs\AI IQ 300`, per user, no admin rights |
| `ai-iq-300_<v>_all.deb` | `dpkg-deb` (Linux, or WSL on Windows) | Linux / Windows + WSL | `/opt/ai-iq-300` (read-only copy), runs from `~/.local/share/ai-iq-300` |
| `AI-IQ-300-<v>-linux.run` | Python only | any | `~/.local/share/ai-iq-300`, no root |
| `AI-IQ-300-<v>.pkg` / `.dmg` | `pkgbuild`, `hdiutil` | macOS | `/Applications/AI IQ 300.app`, runs from `~/Library/Application Support/AI IQ 300` |

GitHub Actions (`.github/workflows/packages.yml`) builds the Windows and Linux packages on every `v*` tag and attaches them to the release. The macOS packages are built on a Mac (`python packaging/build.py macos`) and uploaded by hand: the macOS runner stalled and failed in GitHub Actions.

## Why the app runs from a user folder

AI IQ 300 keeps `data/`, `chat/`, `workspace/`, `.venv` and `frontend/node_modules` next to its own files, exactly like the zip. The Windows installer therefore installs per user; the Linux and macOS packages keep a read-only copy and copy it into a folder you own on the first start and after every update. Your data, chats and the virtual environment stay across updates.

## What each package does

- **Windows:** Start menu entries *AI IQ 300* (`run.bat`) and *Setup and modules* (`install.bat`), an optional desktop shortcut, an uninstaller in Settings > Apps. The finish page opens the setup wizard. The uninstaller stops a running AI IQ 300 (its PID from `data/app_control.json`), removes the app, `.venv`, `node_modules` and the built interface, and asks before deleting `data/`, `chat/` and `workspace/` (a silent uninstall keeps them). Languages: English, Turkish, French, Japanese, Portuguese.
- **Linux `.deb`:** `sudo apt install ./ai-iq-300_<v>_all.deb`. The menu entry *AI IQ 300* and the command `ai-iq-300` start the app; `ai-iq-300 --setup` opens the setup wizard / module manager. Removing the package leaves `~/.local/share/ai-iq-300`.
- **Linux `.run`:** `sh AI-IQ-300-<v>-linux.run` installs or updates into `~/.local/share/ai-iq-300`, adds `~/.local/bin/ai-iq-300`, the menu entry and the icon, then opens the setup wizard.
- **macOS** (when built on a Mac; the GitHub releases carry no macOS package): open the `.dmg` and drag *AI IQ 300* into Applications, or run the `.pkg`. Starting the app opens Terminal with the setup the first time and the app after that. The packages are not signed or notarized yet: the first time, right-click the app and choose Open.

## Checks done on 2026-12-15

- `.exe`: built with Inno Setup 6; silent install into a temporary folder (1213 files, three Start menu shortcuts), silent uninstall removed the files and the shortcuts and kept `data/`.
- `.deb`: built through WSL; `dpkg-deb -I / -c` show the control file, `root:root` owners and executable scripts. The launcher was run in a temporary home: it copied the app and went to setup.
- `.run`: extracted and installed into a temporary home (launcher, menu entry, executable `install.sh`).
- macOS: not built here or in GitHub Actions; it needs a Mac.
