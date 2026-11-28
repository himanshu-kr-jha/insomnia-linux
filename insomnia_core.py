"""Pure logic for Insomnia for Linux: durations, the session clock, battery rules, config.

Nothing here touches D-Bus or GTK, so it can be tested without a desktop session.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path

MAX_SESSION_SECONDS = 30 * 86400

_UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_TOKEN = re.compile(r"(\d+)\s*([dhms])")


def parse_duration(text: str) -> int:
    """Parse a duration into seconds.

    Accepts "90" (minutes), "1h30m", "2h", "1d 4h", "45s", "1:30" (hours:minutes).
    """
    raw = text.strip().lower()
    if not raw:
        raise ValueError("empty duration")
    if raw.isdigit():
        seconds = int(raw) * 60
    elif re.fullmatch(r"\d+:\d{1,2}", raw):
        hours, minutes = raw.split(":")
        if int(minutes) >= 60:
            raise ValueError(f"minutes must be below 60 in {text!r}")
        seconds = int(hours) * 3600 + int(minutes) * 60
    else:
        compact = raw.replace(" ", "")
        if not re.fullmatch(r"(\d+[dhms])+", compact):
            raise ValueError(f"cannot read duration {text!r}; try 90, 1h30m, 2h or 1:30")
        units_seen = set()
        seconds = 0
        for amount, unit in _TOKEN.findall(compact):
            if unit in units_seen:
                raise ValueError(f"unit {unit!r} repeated in {text!r}")
            units_seen.add(unit)
            seconds += int(amount) * _UNIT_SECONDS[unit]
    if seconds <= 0:
        raise ValueError("duration must be longer than zero")
    if seconds > MAX_SESSION_SECONDS:
        raise ValueError("duration can be at most 30 days")
    return seconds


def format_countdown(seconds: float) -> str:
    """Short countdown for the top bar: 04:59, 1:04:59, 2d 3h."""
    s = max(0, int(seconds + 0.999))  # round up so 0:00 only shows at the very end
    days, rem = divmod(s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_human(seconds: float) -> str:
    """Readable length: 1 h 5 min, 45 min, 2 d 3 h, 30 s."""
    s = max(0, int(seconds + 0.999))
    days, rem = divmod(s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days:
        return f"{days} d {hours} h" if hours else f"{days} d"
    if hours:
        return f"{hours} h {minutes} min" if minutes else f"{hours} h"
    if minutes:
        return f"{minutes} min"
    return f"{secs} s"


def boot_clock() -> float:
    """Seconds since boot, counting time spent suspended and immune to wall clock changes."""
    return time.clock_gettime(time.CLOCK_BOOTTIME)


class Session:
    """The countdown. The clock is injected so tests can drive it."""

    def __init__(self, clock=boot_clock):
        self._clock = clock
        self._ends_at: float | None = None

    @property
    def active(self) -> bool:
        return self._ends_at is not None

    def remaining(self) -> float:
        if self._ends_at is None:
            return 0.0
        return max(0.0, self._ends_at - self._clock())

    def expired(self) -> bool:
        return self._ends_at is not None and self._clock() >= self._ends_at

    def start(self, seconds: int) -> None:
        if self.active:
            raise RuntimeError("a session is already running")
        if not 0 < seconds <= MAX_SESSION_SECONDS:
            raise ValueError("duration must be between 1 second and 30 days")
        self._ends_at = self._clock() + seconds

    def extend(self, seconds: int) -> None:
        if not self.active:
            raise RuntimeError("no session is running")
        if seconds <= 0:
            raise ValueError("extension must be longer than zero")
        if self.remaining() + seconds > MAX_SESSION_SECONDS:
            raise ValueError("a session can be at most 30 days long")
        self._ends_at += seconds

    def end(self) -> None:
        self._ends_at = None

    def wall_end_time(self) -> float | None:
        """Wall clock time (epoch seconds) when the session ends."""
        if self._ends_at is None:
            return None
        return time.time() + self.remaining()


@dataclass
class BatteryVerdict:
    end_session: bool
    want_power_saver: bool


def battery_verdict(
    percent: float | None,
    on_battery: bool,
    saver_below: int,
    end_below: int,
    saver_engaged: bool,
) -> BatteryVerdict:
    """Decide what the battery rules want right now.

    Power saver engages below saver_below and lets go 5 points above it, so it does not flap.
    end_below of 0 turns the battery end off.
    """
    if percent is None or not on_battery:
        return BatteryVerdict(end_session=False, want_power_saver=False)
    end = end_below > 0 and percent < end_below
    if saver_engaged:
        saver = percent < saver_below + 5
    else:
        saver = percent < saver_below
    return BatteryVerdict(end_session=end, want_power_saver=saver)


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "insomnia-linux"


def state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "insomnia-linux"


@dataclass
class Config:
    default_minutes: int = 60
    keep_screen_on: bool = False
    show_countdown: bool = True
    battery_rules: bool = True
    power_saver_below: int = 40
    end_below: int = 10
    suspend_if_lid_closed_at_end: bool = True

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        path = path or config_dir() / "config.json"
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        cfg = cls()
        for f in fields(cls):
            if f.name in data and type(data[f.name]) is type(getattr(cfg, f.name)):
                setattr(cfg, f.name, data[f.name])
        cfg.default_minutes = min(max(cfg.default_minutes, 1), MAX_SESSION_SECONDS // 60)
        cfg.power_saver_below = min(max(cfg.power_saver_below, 0), 100)
        cfg.end_below = min(max(cfg.end_below, 0), 100)
        return cfg

    def save(self, path: Path | None = None) -> None:
        path = path or config_dir() / "config.json"
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2) + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
