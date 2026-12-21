import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from esv_calendar.ics import build_calendar, fold, reminder_offsets
from esv_calendar.scraper import dedupe, filter_by_type, parse_matches

FIXTURE = Path(__file__).parent / "fixtures" / "matchplan.json"
REMINDERS = {"minutes_before": [1440], "event_day_at": "09:00", "event_day_fallback_minutes_before": 180}


class ParserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matches = parse_matches(json.loads(FIXTURE.read_text(encoding="utf-8"))["html"])

    def test_all_slots_parsed(self):
        self.assertEqual(len(self.matches), 39)

    def test_rescheduled_games_keep_only_current_slot(self):
        unique = dedupe(self.matches)
        self.assertEqual(len(unique), 36)
        starts = {m.start for m in unique}
        self.assertIn(datetime(2026, 11, 1, 14, 0), starts)
        self.assertNotIn(datetime(2026, 10, 31, 14, 0), starts)
        self.assertIn(datetime(2027, 4, 23, 18, 0), starts)
        self.assertNotIn(datetime(2027, 4, 24, 15, 0), starts)

    def test_fields(self):
        m = next(m for m in self.matches if m.start == datetime(2027, 2, 14, 14, 0))
        self.assertEqual((m.home, m.away), ("SG Bremen/Rhön", "SG SV Grün-Weiß Gospenroda II"))
        self.assertEqual(m.competition, "Kreisliga")
        self.assertEqual(m.match_ref, "ME | 650354071")
        self.assertIn("Geisa", m.venue)
        self.assertTrue(m.url.startswith("https://www.fussball.de/spiel/"))

    def test_second_game_on_same_day_parsed(self):
        same_day = [m for m in self.matches if m.start == datetime(2026, 7, 11, 16, 0)]
        self.assertEqual(len(same_day), 2)

    def test_filter_by_type(self):
        unique = dedupe(self.matches)
        self.assertEqual(len(filter_by_type(unique, ["ME", "PO", "FS"])), 36)
        self.assertEqual(len(filter_by_type(unique, ["pokal"])), 0)
        self.assertEqual(len(filter_by_type(unique, ["po"])), 3)
        self.assertEqual(len(filter_by_type(unique, ["ME"])), 26)

    def test_cancelled_game_detected(self):
        self.assertEqual(sum(m.cancelled for m in self.matches), 1)


class IcsTest(unittest.TestCase):
    def test_calendar_output(self):
        matches = dedupe(parse_matches(json.loads(FIXTURE.read_text(encoding="utf-8"))["html"]))
        ics = build_calendar(matches, "Test", 120, REMINDERS, 24,
                             now=datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 36)
        self.assertIn("DTSTART;TZID=Europe/Berlin:20270214T140000", ics)
        self.assertIn("DTEND;TZID=Europe/Berlin:20270214T160000", ics)
        self.assertIn("SUMMARY:ABGESAGT: ", ics)
        self.assertIn("STATUS:CANCELLED", ics)
        for line in ics.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)

    def test_reminders_day_before_and_event_day_morning(self):
        self.assertEqual(reminder_offsets(datetime(2027, 2, 14, 14, 0), REMINDERS), [1440, 300])

    def test_event_day_reminder_falls_back_for_early_kickoff(self):
        self.assertEqual(reminder_offsets(datetime(2027, 2, 14, 9, 30), REMINDERS), [1440, 180])

    def test_description_has_no_match_ref_and_single_link(self):
        matches = dedupe(parse_matches(json.loads(FIXTURE.read_text(encoding="utf-8"))["html"]))
        ics = build_calendar(matches, "Test", 120, REMINDERS, 24).replace("\r\n ", "")
        self.assertNotIn("ME | ", ics)
        self.assertNotIn("\r\nURL:", ics)
        self.assertEqual(ics.count("https://www.fussball.de/spiel/"), 36)

    def test_calendar_color(self):
        ics = build_calendar([], "Test", 120, REMINDERS, 24, color="#FF3B30")
        self.assertIn("X-APPLE-CALENDAR-COLOR:#FF3B30", ics)
        self.assertNotIn("X-APPLE-CALENDAR-COLOR", build_calendar([], "Test", 120, REMINDERS, 24))

    def test_fold_keeps_utf8_intact(self):
        folded = fold("SUMMARY:" + "ü" * 60)
        self.assertEqual(folded.replace("\r\n ", ""), "SUMMARY:" + "ü" * 60)


if __name__ == "__main__":
    unittest.main()
