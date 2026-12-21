"""Erzeugt die veröffentlichte Kalenderdatei: python -m esv_calendar.build [Ausgabeordner]"""
import json
import sys
from pathlib import Path

from .ics import build_calendar
from .scraper import fetch_matches, filter_by_type

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

    matches = filter_by_type(fetch_matches(config["team_id"]), config["competition_types"])
    if not matches:
        # Lieber fehlschlagen als einen leeren Kalender veröffentlichen (z. B. bei geänderter Seite).
        print("Keine Spiele gefunden – Abbruch, damit der bestehende Kalender erhalten bleibt.", file=sys.stderr)
        return 1

    calendar = build_calendar(
        matches,
        name=config["calendar_name"],
        duration_minutes=config["match_duration_minutes"],
        reminders=config["reminders"],
        color=config.get("calendar_color"),
        refresh_hours=config["refresh_hours"],
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / config["output_file"]).write_bytes(calendar.encode("utf-8"))
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    (out_dir / "index.html").write_text(index.replace("{{ICS_FILE}}", config["output_file"]), encoding="utf-8")
    print(f"{len(matches)} Spiele nach {out_dir / config['output_file']} geschrieben.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
