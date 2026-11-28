<p align="center">
  <img src="docs/logo.svg" alt="Insomnia for Linux logo" width="112">
</p>

<h1 align="center">Insomnia for Linux</h1>

<p align="center">
  <strong>Keep your Linux laptop awake for a set time, even with the lid closed.</strong><br>
  A top bar app and a command line tool. No sudo, nothing left behind.
</p>

<p align="center">
  <a href="https://himanshu-kr-jha.github.io/insomnia-linux/"><strong>Website</strong></a> ·
  <a href="#install"><strong>Install</strong></a> ·
  <a href="#using-it"><strong>Using it</strong></a> ·
  <a href="#how-it-works"><strong>How it works</strong></a> ·
  <a href="#settings"><strong>Settings</strong></a>
</p>

<p align="center">
  <img alt="Linux" src="https://img.shields.io/badge/Linux-GNOME%20%7C%20KDE-2b2f5c?style=flat-square&logo=linux&logoColor=white">
  <img alt="Python 3" src="https://img.shields.io/badge/Python-3.10%2B-2b2f5c?style=flat-square&logo=python&logoColor=white">
  <img alt="No sudo" src="https://img.shields.io/badge/sudo-not%20needed-4f7a5c?style=flat-square">
  <img alt="Tests" src="https://img.shields.io/badge/tests-17%20passing-4f7a5c?style=flat-square">
</p>

---

Start a long build, a download, a training run or a coding agent, close the lid and walk away.
Insomnia keeps the machine awake for exactly as long as you said, then lets it sleep normally again.

It is a Linux take on [krishhgg/Insomnia](https://github.com/krishhgg/Insomnia), a macOS menu bar app.
The macOS app is Swift and AppKit and cannot run on Linux, so this is a rewrite built on the Linux equivalents.

## Features

- **Timed sessions.** Stay awake for 30 minutes, 8 hours or 3 days, then sleep comes back by itself.
- **Lid closed is fine.** The lid switch is held, so closing the lid does not suspend the laptop.
- **Countdown in the top bar.** An eye icon opens during a session, with the time left beside it.
- **Command line control.** `insomnia start 2h` from a script or a coding agent drives the same session.
- **Keep the screen on, if you want.** Optionally stop the screen from blanking and locking during a session.
- **Battery rules.** On battery it switches to power saver below 40% and ends the session below 10%.
- **Sleeps when it is done.** If the lid is closed when the session ends, the laptop suspends.
- **Nothing to clean up.** Every hold belongs to the app's process, so a quit or a crash releases it.

## Install

You need Python 3 with GTK 3 bindings and the Ayatana AppIndicator library.
On Ubuntu and Debian:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 libnotify-bin
git clone https://github.com/himanshu-kr-jha/insomnia-linux.git
cd insomnia-linux
./install.sh
insomnia &
```

On GNOME, tray icons need the AppIndicator extension.
Ubuntu ships it enabled; elsewhere install [AppIndicator and KStatusNotifierItem Support](https://extensions.gnome.org/extension/615/appindicator-support/).

Everything goes under your home folder:

| What | Where |
| --- | --- |
| The app | `~/.local/share/insomnia-linux` |
| The `insomnia` command | `~/.local/bin/insomnia` |
| App grid launcher | `~/.local/share/applications/insomnia-linux.desktop` |
| Start at login (optional) | `~/.config/autostart/insomnia-linux.desktop` |

## Using it

### From the top bar

Click the eye.

| Menu item | What it does |
| --- | --- |
| **Start (1 h)** | Starts a session of your default length |
| **Stay awake 30 minutes ... 8 hours** | Starts a session of that length |
| **Stay awake for...** | Enter days, hours and minutes; this becomes your default |
| **Add 15 minutes ... Add time...** | Adds time during a session |
| **End session** | Ends it now |
| **Keep the screen on and unlocked** | Stops the screen blanking and locking during a session |
| **Show the countdown in the top bar** | Shows or hides the time left |
| **Battery rules** | Power saver below 40%, end below 10%, on battery only |
| **Start at login** | Starts Insomnia with your desktop session |

A middle click on the eye starts the default length straight away.

### From the terminal

```bash
insomnia start 2h      # also 90 (minutes), 45m, 1h30m, 1d 4h, 1:30
insomnia extend 30m
insomnia status
insomnia end
```

Each command prints one line and talks to the running app.
It exits with 1 when the app is not running or refuses, for example a second `start` while a session runs.

```console
$ insomnia start 2h
Awake for 2 h, until 22:48.
$ insomnia status
Awake: 1 h 59 min left, until 22:48.
$ insomnia end
Session ended. Normal sleep settings apply again.
```

### For coding agents

Tell your agent to wrap long work like this:

```bash
insomnia start 3h && long-running-job; insomnia end
```

## How it works

| macOS Insomnia | Insomnia for Linux |
| --- | --- |
| `sudo pmset disablesleep 1`, with a sudoers rule | systemd-logind block inhibitor on `handle-lid-switch:idle`, no sudo |
| Stops idle sleep | GNOME session inhibitor for automatic suspend |
| Keep the screen on (`caffeinate -d`) | GNOME idle inhibitor, or `org.freedesktop.ScreenSaver` on KDE and others |
| Low Power Mode below 40% | power-profiles-daemon `power-saver` hold |
| Ends below 10% battery | Same, read from UPower |
| Sleeps the Mac if the lid is closed at the end | Suspends through logind |
| Recovery journal and a `launchd` backstop | Not needed, see below |

```mermaid
sequenceDiagram
    participant You
    participant Insomnia
    participant logind as systemd-logind
    participant GNOME
    You->>Insomnia: insomnia start 2h
    Insomnia->>logind: Inhibit("handle-lid-switch:idle", block)
    logind-->>Insomnia: file descriptor
    Insomnia->>GNOME: Inhibit(suspend [+ idle])
    Note over Insomnia: counts down
    Insomnia->>GNOME: Uninhibit
    Insomnia->>logind: close the file descriptor
    Insomnia->>logind: Suspend, if the lid is closed
```

On macOS, the app changes a system setting and has to change it back, so it needs a journal and a background agent for crashes.
On Linux, an inhibitor lives exactly as long as the process that holds it.
If Insomnia quits, crashes or is killed with `kill -9`, logind and GNOME drop the holds at once, and the system is back to normal.

Suspending from the system menu keeps working during a session.
Only automatic sleep and the lid switch are held.

## Settings

The menu covers the common switches.
Everything is in `~/.config/insomnia-linux/config.json`; restart the app after editing it.

| Setting | Default | Meaning |
| --- | --- | --- |
| `default_minutes` | `60` | Length of **Start** and of a middle click |
| `keep_screen_on` | `false` | Keep the screen on and unlocked during a session |
| `show_countdown` | `true` | Show the time left in the top bar |
| `battery_rules` | `true` | Use the two battery thresholds below |
| `power_saver_below` | `40` | Switch to power saver below this battery percentage |
| `end_below` | `10` | End the session below this percentage; `0` turns it off |
| `suspend_if_lid_closed_at_end` | `true` | Suspend when a session ends with the lid closed |

Logs are in `~/.local/state/insomnia-linux/insomnia.log`.

## Safety

A closed laptop gets warmer, so keep it on a hard, ventilated surface, not in a bag.
The battery rules only work while the app runs.

## Not ported

These macOS-only extras are left out: freezing chat apps on lid close, muting audio, the keyboard backlight, the iPhone hotspot handoff, tmux nudges and the Chrome throttling fix.
The heat rules are left out too, because Linux thermal sensors and trip points vary too much between machines to trust them.

## Development

```bash
python3 -m unittest discover -s tests
```

| File | What it holds |
| --- | --- |
| `insomnia` | The app, the system holds and the command line |
| `insomnia_core.py` | Durations, the session clock, battery rules and settings, with no GTK |
| `tests/test_core.py` | Unit tests for the core |
| `docs/` | The project website |

## Uninstall

```bash
./uninstall.sh           # the app, the command, the launcher and autostart
./uninstall.sh --purge   # also settings and logs
```

## Credits

The idea, the timed-session design and the battery rule defaults come from [Insomnia](https://github.com/krishhgg/Insomnia) by krishhgg.
