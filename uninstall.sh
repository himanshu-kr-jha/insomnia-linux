#!/usr/bin/env bash
# Removes Insomnia for Linux. Pass --purge to also remove settings and logs.
set -euo pipefail

DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"

# Quitting ends any running session; the holds go away with the process anyway.
pkill -TERM -f "$DATA/insomnia-linux/insomnia" 2>/dev/null || true

rm -rf "$DATA/insomnia-linux"
rm -f "$HOME/.local/bin/insomnia" "$DATA/applications/insomnia-linux.desktop" "$CONF/autostart/insomnia-linux.desktop"

if [[ "${1:-}" == "--purge" ]]; then
  rm -rf "$CONF/insomnia-linux" "${XDG_STATE_HOME:-$HOME/.local/state}/insomnia-linux"
fi
echo "Insomnia for Linux removed."
