#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
APP_NAME="FloatingTimer"
APP_ID="floating-timer"
BIN_DIR="$PREFIX/bin"
APP_DIR="$PREFIX/share/applications"
ICON_ROOT="$PREFIX/share/icons/hicolor"
DESKTOP_FILE="$APP_DIR/$APP_ID.desktop"

usage() {
    echo "Usage: $0 [--uninstall]"
    echo
    echo "Builds the app with PyInstaller and installs it to $PREFIX"
    echo "(binary, icon, and desktop entry). Override the location with PREFIX=..."
}

refresh_caches() {
    command -v update-desktop-database >/dev/null 2>&1 && \
        update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
    command -v gtk-update-icon-cache >/dev/null 2>&1 && \
        gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
    command -v kbuildsycoca6 >/dev/null 2>&1 && \
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
}

uninstall() {
    rm -f "$BIN_DIR/$APP_NAME" "$DESKTOP_FILE"
    find "$ICON_ROOT" -name "$APP_ID.png" -delete 2>/dev/null || true
    refresh_caches
    echo "Uninstalled $APP_NAME from $PREFIX"
}

if [[ "${1:-}" == "--uninstall" ]]; then
    uninstall
    exit 0
elif [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    usage
    exit 0
fi

cd "$REPO_DIR"

echo "==> Preparing virtual environment"
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt pyinstaller

echo "==> Building with PyInstaller"
.venv/bin/pyinstaller --noconfirm --clean FloatingTimer.spec >/dev/null

echo "==> Installing to $PREFIX"
install -Dm755 dist/"$APP_NAME" "$BIN_DIR/$APP_NAME"

echo "==> Installing icons"
.venv/bin/python - "$REPO_DIR/icon.png" "$ICON_ROOT" "$APP_ID" <<'PY'
import os
import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

src, icon_root, app_id = sys.argv[1:4]
image = QImage(src)
if image.isNull():
    raise SystemExit(f"Could not load icon: {src}")

for size in (16, 24, 32, 48, 64, 128, 256, 512):
    scaled = image.scaled(
        size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation
    )
    out = f"{icon_root}/{size}x{size}/apps/{app_id}.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not scaled.save(out, "PNG"):
        raise SystemExit(f"Could not write icon: {out}")
PY

echo "==> Writing desktop entry"
mkdir -p "$APP_DIR"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Floating Timer
GenericName=Countdown Timer
Comment=Always-on-top floating countdown timer
Exec="$BIN_DIR/$APP_NAME"
TryExec=$BIN_DIR/$APP_NAME
Icon=$APP_ID
Terminal=false
Categories=Utility;Clock;
Keywords=timer;countdown;pomodoro;stopwatch;
StartupNotify=false
StartupWMClass=$APP_NAME
EOF
chmod 644 "$DESKTOP_FILE"

refresh_caches

echo
echo "Installed:"
echo "  $BIN_DIR/$APP_NAME"
echo "  $DESKTOP_FILE"
echo
echo "Launch it from your app menu (search \"Floating Timer\") or run: $BIN_DIR/$APP_NAME"
