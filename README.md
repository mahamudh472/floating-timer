# Floating Timer

An always-on-top, borderless countdown timer for the desktop, built with
PySide6. It lives in the system tray, remembers its position and task name,
and automatically shrinks into a small pill while running.

## Features

- Always on top, borderless, and draggable
- Task name and countdown display
- System tray icon (Show / Quit)
- Saves position, task, and duration between launches
- Compact mode while running; hover to reveal controls
- `Space` = Start/Pause, `Ctrl+R` = Reset
- Window appears on all virtual desktops (KDE Plasma / X11)

## Install

Build the app and install it for the current user (binary, icon, and desktop
entry) with:

```bash
./install.sh
```

This creates a local virtual environment, builds a self-contained executable
with PyInstaller, and installs:

- `~/.local/bin/FloatingTimer`
- `~/.local/share/applications/floating-timer.desktop`
- icons under `~/.local/share/icons/hicolor/`

Launch **Floating Timer** from your application menu, or run:

```bash
~/.local/bin/FloatingTimer
```

To install somewhere else, set `PREFIX`:

```bash
PREFIX=/opt/floating-timer ./install.sh
```

To remove the installed binary, icon, and desktop entry:

```bash
./install.sh --uninstall
```

## Run from source

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Build only

```bash
.venv/bin/pyinstaller --noconfirm --clean FloatingTimer.spec
./dist/FloatingTimer
```
