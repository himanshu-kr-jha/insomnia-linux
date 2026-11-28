#!/usr/bin/env bash
# Installs Insomnia for Linux for the current user. No sudo, no system files.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/insomnia-linux"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

missing=()
python3 -c 'import gi; gi.require_version("Gtk", "3.0")' 2>/dev/null || missing+=(python3-gi gir1.2-gtk-3.0)
python3 -c 'import gi; gi.require_version("AyatanaAppIndicator3", "0.1")' 2>/dev/null || missing+=(gir1.2-ayatanaappindicator3-0.1)
command -v notify-send >/dev/null || missing+=(libnotify-bin)
if ((${#missing[@]})); then
  echo "Missing packages. Install them, then run this again:"
  echo "  sudo apt install ${missing[*]}"
  exit 1
fi
if [[ "${XDG_CURRENT_DESKTOP:-}" == *GNOME* ]] && command -v gnome-extensions >/dev/null; then
  if ! gnome-extensions list --enabled | grep -q -e appindicator -e ubuntu-appindicators; then
    echo "Note: GNOME needs the AppIndicator extension to show tray icons."
    echo "  On Ubuntu: gnome-extensions enable ubuntu-appindicators@ubuntu.com"
  fi
fi

mkdir -p "$DEST/icons" "$BIN" "$APPS"
install -m 755 "$SRC/insomnia" "$DEST/insomnia"
install -m 644 "$SRC/insomnia_core.py" "$DEST/insomnia_core.py"
install -m 644 "$SRC"/icons/*.svg "$DEST/icons/"
ln -sf "$DEST/insomnia" "$BIN/insomnia"

cat > "$APPS/insomnia-linux.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Insomnia
Comment=Keep the computer awake for a set time
Exec=$DEST/insomnia
Icon=$DEST/icons/insomnia-open-symbolic.svg
Categories=Utility;
Keywords=awake;sleep;caffeine;inhibit;lid;
EOF

# An autostart entry written by an older copy keeps working because it points at $DEST.
echo "Installed to $DEST"
echo "Run it: insomnia   (or open Insomnia from the app grid)"
[[ ":$PATH:" == *":$BIN:"* ]] || echo "Add $BIN to your PATH to use the insomnia command."
