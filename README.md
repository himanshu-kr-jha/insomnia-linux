# Insomnia for Linux

A Linux port of the idea behind [krishhgg/Insomnia](https://github.com/krishhgg/Insomnia): keep the computer awake for a set time, from the top bar or a script, and let it sleep normally again when the time is up.
The macOS app is Swift and AppKit and depends on `pmset`, `launchd` and the macOS menu bar, so it cannot run on Linux.
This is a rewrite in Python with GTK, built on the Linux equivalents.

## How it keeps the machine awake

| macOS Insomnia | Insomnia for Linux |
| --- | --- |
| `sudo pmset disablesleep 1` (needs a sudoers rule) | systemd-logind block inhibitor on `handle-lid-switch:idle`, no sudo |
| Stops idle sleep | GNOME session inhibitor for automatic suspend |
| "Keep the screen on and unlocked" (`caffeinate -d`) | GNOME idle inhibitor (or `org.freedesktop.ScreenSaver` on KDE and others) |
| Low Power Mode below 40% battery | power-profiles-daemon `power-saver` hold |
| Ends the session below 10% battery | Same, read from UPower |
| Sleeps the Mac if the lid is closed when the session ends | Suspends through logind if the lid is closed |
| Recovery journal and a `launchd` backstop | Not needed: every hold belongs to the process, so the system drops it when the app quits or crashes |

Suspending from the system menu still works during a session.
Only automatic sleep and the lid switch are held.

## Install

Needs Python 3 with GTK 3 bindings and the Ayatana AppIndicator library.
On Ubuntu with GNOME you also need the AppIndicator extension, which Ubuntu enables by default.

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 libnotify-bin   # if missing
./install.sh
insomnia &
```

Everything goes under your home folder: the app in `~/.local/share/insomnia-linux`, the `insomnia` command in `~/.local/bin`, and a launcher in the app grid.
Turn on "Start at login" in the menu to start it with your session.

## Using it

Click the eye in the top bar.
Pick a length, or "Stay awake for..." to enter days, hours and minutes.
During a session the countdown shows next to the eye, and the menu offers more time or "End session".
A middle click on the eye starts the default length.

From a script or a coding agent:

```bash
insomnia start 2h       # also 90 (minutes), 45m, 1h30m, 1d 4h, 1:30
insomnia extend 30m
insomnia status
insomnia end
```

These talk to the running app and print one line.
They exit 1 when the app is not running or refuses, such as a second `start`.

## Settings

The menu holds the common switches.
Everything else lives in `~/.config/insomnia-linux/config.json`:

```json
{
  "default_minutes": 60,
  "keep_screen_on": false,
  "show_countdown": true,
  "battery_rules": true,
  "power_saver_below": 40,
  "end_below": 10,
  "suspend_if_lid_closed_at_end": true
}
```

An `end_below` of 0 turns the battery end off.
Restart the app after editing the file.
Logs are in `~/.local/state/insomnia-linux/insomnia.log`.

## Not ported

The macOS-only extras are left out: freezing chat apps on lid close, muting audio, keyboard backlight, the iPhone hotspot handoff, tmux nudges and the Chrome throttling fix.
The heat rules are left out too, because Linux thermal sensors and trip points vary too much between machines to trust them.

A closed lid on a laptop blocks airflow on some machines, so keep it on a hard, ventilated surface, not in a bag.

## Development

```bash
python3 -m unittest discover -s tests
```

## Uninstall

```bash
./uninstall.sh           # app, command, launcher and autostart entry
./uninstall.sh --purge   # also settings and logs
```
