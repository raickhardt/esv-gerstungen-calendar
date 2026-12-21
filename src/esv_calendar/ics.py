"""Erzeugt einen iCalendar-Feed (RFC 5545) aus einer Spielliste."""
from datetime import datetime, timedelta, timezone
from typing import Iterable, List

from .scraper import Match

UID_DOMAIN = "esv-gerstungen-calendar"

VTIMEZONE_BERLIN = [
    "BEGIN:VTIMEZONE",
    "TZID:Europe/Berlin",
    "X-LIC-LOCATION:Europe/Berlin",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:+0100",
    "TZOFFSETTO:+0200",
    "TZNAME:CEST",
    "DTSTART:19700329T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:+0200",
    "TZOFFSETTO:+0100",
    "TZNAME:CET",
    "DTSTART:19701025T030000",
    "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
]


def escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
        .replace("\r\n", "\\n").replace("\n", "\\n")
    )


def fold(line: str) -> str:
    """Faltet Zeilen auf max. 75 Oktette (UTF-8-sicher)."""
    out, current, size = [], "", 0
    for char in line:
        char_size = len(char.encode("utf-8"))
        limit = 75 if not out else 74
        if size + char_size > limit:
            out.append(current)
            current, size = "", 0
        current += char
        size += char_size
    out.append(current)
    return "\r\n ".join(out)


def _alarm(minutes: int, title: str) -> List[str]:
    return [
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{escape(title)}",
        f"TRIGGER:-PT{minutes}M",
        "END:VALARM",
    ]


def match_title(match: Match) -> str:
    title = f"{match.home} : {match.away}"
    return f"ABGESAGT: {title}" if match.cancelled else title


def reminder_offsets(start: datetime, reminders: dict) -> List[int]:
    """Minuten vor Spielbeginn: feste Vorlaufzeiten plus eine Erinnerung am Spieltag zur eingestellten Uhrzeit."""
    offsets = list(reminders.get("minutes_before", []))
    at = reminders.get("event_day_at")
    if at:
        hour, minute = (int(part) for part in at.split(":"))
        until_start = int((start - start.replace(hour=hour, minute=minute)).total_seconds() // 60)
        # Beginnt das Spiel kurz nach (oder vor) der Uhrzeit, wäre die Erinnerung sinnlos.
        offsets.append(until_start if until_start >= 60 else reminders.get("event_day_fallback_minutes_before", 180))
    return sorted(set(offsets), reverse=True)


def build_event(match: Match, duration: timedelta, reminders: dict, stamp: str) -> List[str]:
    lines = [
        "BEGIN:VEVENT",
        f"UID:{match.game_id}@{UID_DOMAIN}",
        f"DTSTAMP:{stamp}",
    ]
    if match.time_known:
        end = match.start + duration
        lines += [
            f"DTSTART;TZID=Europe/Berlin:{match.start:%Y%m%dT%H%M%S}",
            f"DTEND;TZID=Europe/Berlin:{end:%Y%m%dT%H%M%S}",
        ]
    else:
        lines += [
            f"DTSTART;VALUE=DATE:{match.start:%Y%m%d}",
            f"DTEND;VALUE=DATE:{match.start + timedelta(days=1):%Y%m%d}",
        ]
    title = match_title(match)
    lines.append(f"SUMMARY:{escape(title)}")
    if match.venue:
        lines.append(f"LOCATION:{escape(match.venue)}")

    description = [match.competition]
    if match.match_ref:
        description.append(match.match_ref)
    if match.status:
        description.append(f"Status: {match.status}")
    if match.other_date:
        description.append(f"Abweichender Termin laut fussball.de: {match.other_date}")
    if not match.time_known:
        description.append("Uhrzeit noch offen")
    if match.url:
        description.append(f"Zum Spiel: {match.url}")
        lines.append(f"URL:{match.url}")
    lines.append(f"DESCRIPTION:{escape(chr(10).join(p for p in description if p))}")
    lines.append(f"STATUS:{'CANCELLED' if match.cancelled else 'CONFIRMED'}")
    if match.time_known and not match.cancelled:
        for minutes in reminder_offsets(match.start, reminders):
            lines += _alarm(minutes, title)
    lines.append("END:VEVENT")
    return lines


def build_calendar(matches: Iterable[Match], name: str, duration_minutes: int,
                   reminders: dict, refresh_hours: int, now: datetime = None,
                   color: str = None) -> str:
    now = now or datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    duration = timedelta(minutes=duration_minutes)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//esv-gerstungen-calendar//DE",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape(name)}",
        "X-WR-TIMEZONE:Europe/Berlin",
        f"REFRESH-INTERVAL;VALUE=DURATION:PT{refresh_hours}H",
        f"X-PUBLISHED-TTL:PT{refresh_hours}H",
        *VTIMEZONE_BERLIN,
    ]
    if color:
        # Apple- und Outlook-Variante der Kalenderfarbe; Clients nutzen sie als Vorschlag beim Abonnieren.
        lines[6:6] = [f"X-APPLE-CALENDAR-COLOR:{color}", f"X-WR-CALCOLOR:{color}"]
    for match in matches:
        lines += build_event(match, duration, reminders, stamp)
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"
