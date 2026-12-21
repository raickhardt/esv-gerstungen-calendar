"""Liest den Spielplan einer Mannschaft von fussball.de."""
import html
import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Optional

BASE_URL = (
    "https://www.fussball.de/ajax.team.matchplan/-/mime-type/JSON/mode/PAGE/"
    "prev-season-allowed/false/show-filter/false/team-id/{team_id}"
    "/max/{max}/offset/{offset}/show-venues/checked"
    "/datum-von/{von}/datum-bis/{bis}"
)
PAGE_SIZE = 100
MAX_PAGES = 10


@dataclass
class Match:
    game_id: str
    start: datetime  # lokale Zeit (Europe/Berlin); bei unbekannter Uhrzeit 00:00
    time_known: bool
    competition: str
    match_ref: str  # z. B. "ME | 650354071"
    home: str
    away: str
    venue: Optional[str]
    url: Optional[str]
    status: Optional[str]  # z. B. "Absetzung"
    # Bei verlegten Spielen führt fussball.de den veralteten Terminslot weiter und nennt dort den anderen Termin.
    other_date: Optional[str] = None

    @property
    def cancelled(self) -> bool:
        return bool(self.status and "absetzung" in self.status.lower())


def season_range(today: date):
    """Saison läuft von 1. Juli bis 31. Juli des Folgejahres (inkl. Puffer)."""
    start_year = today.year if today.month >= 7 else today.year - 1
    return date(start_year, 7, 1), date(start_year + 1, 7, 31)


def _clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\s+", " ", text.replace("\u200b", "")).strip()


def parse_matches(fragment: str) -> List[Match]:
    """Parst das HTML-Fragment der Spielplan-Tabelle."""
    matches = []
    blocks = re.split(r'<tr class="row-headline[^"]*">', fragment)[1:]
    for block in blocks:
        headline = re.match(r'\s*<td[^>]*>(.*?)</td>', block, re.S)
        if not headline:
            continue
        date_m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", headline.group(1))
        if not date_m:
            continue
        time_m = re.search(r"(\d{1,2}):(\d{2})", headline.group(1))
        day, month, year = (int(g) for g in date_m.groups())
        hour, minute = (int(g) for g in time_m.groups()) if time_m else (0, 0)

        clubs = [_clean(c) for c in re.findall(r'class="club-name">(.*?)</div>', block, re.S)]
        if len(clubs) < 2:
            continue

        competition = re.search(r'class="column-team">\s*<a[^>]*>(.*?)</a>', block, re.S)
        match_ref = re.search(r'<td colspan="2">\s*<a[^>]*>(.*?)</a>', block, re.S)
        url = re.search(r'href="(https://www\.fussball\.de/spiel/[^"]+)"', block)
        venue = re.search(r'row-venue[^>]*>.*?<td colspan="3">(.*?)</td>', block, re.S)
        status = re.search(r'class="info-text">(.*?)</span>', block, re.S)

        info = _clean(status.group(1)) if status else None
        is_date = bool(info and re.match(r"\d{2}\.\d{2}\.\d{4}", info))

        game_id = url.group(1).rstrip("/").rsplit("/", 1)[-1] if url else None
        ref = _clean(match_ref.group(1)) if match_ref else ""
        if not game_id:
            game_id = re.sub(r"\W+", "", ref) or f"{year}{month:02d}{day:02d}{hour:02d}{minute:02d}"

        matches.append(
            Match(
                game_id=game_id,
                start=datetime(year, month, day, hour, minute),
                time_known=bool(time_m),
                competition=_clean(competition.group(1)) if competition else "",
                match_ref=ref,
                home=clubs[0],
                away=clubs[1],
                venue=(_clean(venue.group(1)) or None) if venue else None,
                url=url.group(1) if url else None,
                status=None if is_date else info,
                other_date=info if is_date else None,
            )
        )
    return matches


def dedupe(matches: List[Match]) -> List[Match]:
    """Eine Spiel-ID kann mehrfach vorkommen (verlegte Spiele); der aktuelle Slot hat keinen Datums-Hinweis."""
    unique = {}
    for m in matches:
        known = unique.get(m.game_id)
        if known is None or (known.other_date and not m.other_date):
            unique[m.game_id] = m
    return sorted(unique.values(), key=lambda m: m.start)


def filter_by_type(matches: List[Match], types: List[str]) -> List[Match]:
    """Behält nur Spiele, deren Kürzel (z. B. ME, PO, FS aus "ME | 650354071") erlaubt ist."""
    allowed = {t.upper() for t in types}
    return [m for m in matches if m.match_ref.split("|")[0].strip().upper() in allowed]


def fetch_matches(team_id: str, today: Optional[date] = None) -> List[Match]:
    von, bis = season_range(today or date.today())
    result, offset = [], 0
    for _ in range(MAX_PAGES):
        url = BASE_URL.format(
            team_id=team_id, max=PAGE_SIZE, offset=offset,
            von=von.isoformat(), bis=bis.isoformat(),
        )
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (esv-gerstungen-calendar)"})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
        result.extend(parse_matches(data.get("html", "")))
        if data.get("final", True):
            break
        offset += PAGE_SIZE

    return dedupe(result)
