import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.dataclass import GradeRace, LocationName
from modules.json import json_serial
from modules.nar import enrich_race_time
from modules.nar_history import TOKYO, load_nar_history, race_key

TODAY = dt.date(2026, 12, 13)
LOCATION = LocationName.SONODA
DETAIL = "テストカップ"


def race_at(day, hour=0):
    return GradeRace(
        LOCATION, DETAIL, DETAIL, "JpnIII",
        dt.datetime.combine(day, dt.time(hour), TOKYO),
        race_number=10 if hour else None,
    )


class NarHistoryTests(unittest.TestCase):
    def load(self, races):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "previous.json"
            file.write_text(json.dumps({"races": races}, default=json_serial))
            return load_nar_history(str(file))

    def test_generated_json_round_trip_ignores_all_day(self):
        timed = race_at(TODAY, 16)
        all_day = race_at(TODAY - dt.timedelta(days=1))
        # All-day JSON values are generated at process-local midnight in CI.
        result = self.load([timed, all_day])
        self.assertEqual(result, {race_key(TODAY, LOCATION, DETAIL): (timed.start_at, 10)})

    def test_ambiguous_match_does_not_copy_a_time(self):
        self.assertEqual(self.load([race_at(TODAY, 15), race_at(TODAY, 16)]), {})

    def test_missing_file_and_invalid_document_fail_instead_of_resetting(self):
        self.assertEqual(load_nar_history(None), {})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "previous.json"
            with self.assertRaises(FileNotFoundError):
                load_nar_history(str(path))
            path.write_text('{"races": []}')
            with self.assertRaises(ValueError):
                load_nar_history(str(path))

    @patch("modules.nar.get_start_time_and_race_number")
    def test_window_and_previous_vs_fresh_values(self, lookup):
        for offset in (-365, -2, -1, 0, 5, 6):
            with self.subTest(offset=offset):
                day = TODAY + dt.timedelta(days=offset)
                old = race_at(day, 15)
                race = race_at(day)
                fresh_start = old.start_at.replace(hour=16)
                lookup.reset_mock()
                lookup.return_value = (fresh_start, 11)
                enrich_race_time(race, TODAY, self.load([old]))
                if -1 <= offset <= 5:
                    lookup.assert_called_once()
                    self.assertEqual((race.start_at, race.race_number), (fresh_start, 11))
                else:
                    lookup.assert_not_called()
                    self.assertEqual((race.start_at, race.race_number), (old.start_at, 10))

    @patch("modules.nar.bsc.get_soup", return_value=None)
    def test_unavailable_detail_keeps_known_time_and_leaves_unknown_untimed(self, get_soup):
        previous = race_at(TODAY, 16)
        known = race_at(TODAY)
        unknown = race_at(TODAY)
        enrich_race_time(known, TODAY, self.load([previous]))
        enrich_race_time(unknown, TODAY, {})
        self.assertEqual((known.start_at, known.race_number), (previous.start_at, 10))
        self.assertEqual(unknown.start_at.time(), dt.time())
        self.assertIsNone(unknown.race_number)
        self.assertEqual(get_soup.call_count, 2)
