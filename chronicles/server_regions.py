"""Server region definitions and DST-aware local timezones for Chronicles Raid Timer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Optional

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]
    ZoneInfoNotFoundError = Exception  # type: ignore[assignment]


@dataclass(frozen=True)
class ServerRegion:
    """Represents a supported Chronicles game server location and timezone."""

    id: str
    group: str
    label: str
    short_code: str
    iana_tz: str


SERVER_REGIONS: tuple[ServerRegion, ...] = (
    ServerRegion("americas_us_east", "Americas", "Americas — US East", "NA-E", "America/New_York"),
    ServerRegion("americas_us_west", "Americas", "Americas — US West", "NA-W", "America/Los_Angeles"),
    ServerRegion("americas_sao_paulo", "Americas", "Americas — São Paulo", "SA", "America/Sao_Paulo"),
    ServerRegion("europe_germany", "Europe", "Europe — Germany", "EU", "Europe/Berlin"),
    ServerRegion("asia_seoul", "Asia", "Asia — Seoul", "KR", "Asia/Seoul"),
    ServerRegion("asia_hong_kong", "Asia", "Asia — Hong Kong", "HK", "Asia/Hong_Kong"),
    ServerRegion("asia_singapore", "Asia", "Asia — Singapore", "SG", "Asia/Singapore"),
    ServerRegion("utc", "Legacy", "UTC (Universal Time)", "UTC", "UTC"),
)

DEFAULT_SERVER_REGION = "europe_germany"
_REGION_MAP: dict[str, ServerRegion] = {r.id: r for r in SERVER_REGIONS}


def _nth_sunday(year: int, month: int, nth: int) -> int:
    """Return the day-of-month for the nth Sunday (1-indexed) in month."""
    first = datetime(year, month, 1)
    offset = (6 - first.weekday()) % 7
    return 1 + offset + (nth - 1) * 7


def _last_sunday(year: int, month: int) -> int:
    """Return the day-of-month for the last Sunday in month."""
    if month == 12:
        last_day = datetime(year, 12, 31)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(days=1)
    offset = (last_day.weekday() - 6) % 7
    return last_day.day - offset


class _USDstTz(tzinfo):
    """Pure-Python US DST timezone (starts 2nd Sun Mar 02:00, ends 1st Sun Nov 02:00)."""

    def __init__(self, std_hours: int, std_name: str, dst_name: str):
        self._std = timedelta(hours=std_hours)
        self._dst_delta = timedelta(hours=1)
        self._std_name = std_name
        self._dst_name = dst_name

    def _is_dst(self, dt: Optional[datetime]) -> bool:
        if dt is None:
            return False
        y = dt.year
        mar_sun = _nth_sunday(y, 3, 2)
        nov_sun = _nth_sunday(y, 11, 1)
        dst_start = datetime(y, 3, mar_sun, 2, 0)
        dst_end = datetime(y, 11, nov_sun, 2, 0)
        naive = dt.replace(tzinfo=None)
        if dst_start <= naive < dst_end:
            # Handle the ambiguous fold hour (01:00..02:00 on first Sunday of Nov)
            if naive >= dst_end - self._dst_delta and getattr(dt, "fold", 0) == 1:
                return False
            return True
        return False

    def utcoffset(self, dt: Optional[datetime]) -> timedelta:
        return self._std + (self._dst_delta if self._is_dst(dt) else timedelta(0))

    def dst(self, dt: Optional[datetime]) -> timedelta:
        return self._dst_delta if self._is_dst(dt) else timedelta(0)

    def tzname(self, dt: Optional[datetime]) -> str:
        return self._dst_name if self._is_dst(dt) else self._std_name


class _EUDstTz(tzinfo):
    """Pure-Python EU CET/CEST timezone (last Sun Mar 01:00 UTC to last Sun Oct 01:00 UTC)."""

    def __init__(self) -> None:
        self._std = timedelta(hours=1)
        self._dst_delta = timedelta(hours=1)

    def _is_dst(self, dt: Optional[datetime]) -> bool:
        if dt is None:
            return False
        y = dt.year
        mar_sun = _last_sunday(y, 3)
        oct_sun = _last_sunday(y, 10)
        dst_start_local = datetime(y, 3, mar_sun, 2, 0)
        dst_end_local = datetime(y, 10, oct_sun, 3, 0)
        naive = dt.replace(tzinfo=None)
        if dst_start_local <= naive < dst_end_local:
            if naive >= dst_end_local - self._dst_delta and getattr(dt, "fold", 0) == 1:
                return False
            return True
        return False

    def utcoffset(self, dt: Optional[datetime]) -> timedelta:
        return self._std + (self._dst_delta if self._is_dst(dt) else timedelta(0))

    def dst(self, dt: Optional[datetime]) -> timedelta:
        return self._dst_delta if self._is_dst(dt) else timedelta(0)

    def tzname(self, dt: Optional[datetime]) -> str:
        return "CEST" if self._is_dst(dt) else "CET"


_FALLBACK_TZ: dict[str, tzinfo] = {
    "America/New_York": _USDstTz(-5, "EST", "EDT"),
    "America/Los_Angeles": _USDstTz(-8, "PST", "PDT"),
    "America/Sao_Paulo": timezone(timedelta(hours=-3), "BRT"),
    "Europe/Berlin": _EUDstTz(),
    "Asia/Seoul": timezone(timedelta(hours=9), "KST"),
    "Asia/Hong_Kong": timezone(timedelta(hours=8), "HKT"),
    "Asia/Singapore": timezone(timedelta(hours=8), "SGT"),
    "UTC": timezone.utc,
}


def get_server_region(region_id: str) -> ServerRegion:
    """Return a valid ServerRegion descriptor, falling back to Europe — Germany."""
    return _REGION_MAP.get(region_id, _REGION_MAP[DEFAULT_SERVER_REGION])


def get_server_tzinfo(region_id: str) -> tzinfo:
    """Return a tzinfo for ``region_id`` using ZoneInfo if available or built-in DST rules."""
    region = get_server_region(region_id)
    if region.iana_tz == "UTC":
        return timezone.utc
    if ZoneInfo is not None:
        try:
            return ZoneInfo(region.iana_tz)
        except ZoneInfoNotFoundError:
            pass
    return _FALLBACK_TZ.get(region.iana_tz, timezone.utc)
