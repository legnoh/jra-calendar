import unittest
from datetime import date
from unittest.mock import patch

from bs4 import BeautifulSoup

from modules.nar import get_grade_races_by_year


class GetGradeRacesByYearTests(unittest.TestCase):
    def test_parses_japanese_weekdays_and_holidays_without_locale(self):
        for suffix in ("(月)", "(火祝)", "(水休)", "(木振)"):
            with self.subTest(suffix=suffix):
                soup = BeautifulSoup(
                    f"""
                    <div id="list"><div class="month"><ul><li class="js-item">
                      <p>1月2日{suffix}</p><p>大井 </p>
                      <h4 class="jpn1">テストステークス</h4>
                    </li></ul></div></div>
                    """,
                    "html.parser",
                )
                with patch("modules.nar.bsc.get_soup", return_value=soup):
                    races = get_grade_races_by_year(2099)

                self.assertEqual(len(races), 1)
                self.assertEqual(races[0].start_at, date(2099, 1, 2))
                self.assertEqual(races[0].end_at, date(2099, 1, 3))
                self.assertEqual(races[0].name, "テストS")


if __name__ == "__main__":
    unittest.main()
