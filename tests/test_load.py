import json
import tempfile
import unittest
from pathlib import Path

from sutradhar import load

HEADER = "tender_id,authority,title_as_listed,bid_close,source_url\n"


class Listing(unittest.TestCase):
    def read(self, body):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "x.csv")
            path.write_text(HEADER + body, encoding="utf-8")
            return load.listing(path, city="Kanpur")

    def test_keeps_road_and_line_works_and_drops_the_rest(self):
        works = self.read("a,KMC,CC road ward 3,2026-01-01,https://e.invalid/a\n"
                          "b,JK,Repair of pump ward 3,2026-01-01,https://e.invalid/b\n"
                          "c,JK,Sewer line ward 3,,https://e.invalid/c\n")
        self.assertEqual([(w.tender_id, w.kind) for w in works], [("a", "road"), ("c", "sewer")])

    def test_a_retendered_work_is_counted_once_with_its_latest_date(self):
        works = self.read("a,JK,Sewer line at 101/01 ward 3,2026-05-01,https://e.invalid/a\n"
                          "b,JK,  sewer LINE at 101/01  Ward 3,2026-07-01,https://e.invalid/b\n")
        self.assertEqual([(w.tender_id, str(w.bid_close)) for w in works], [("b", "2026-07-01")])


class Extraction(unittest.TestCase):
    notice = {"notice_date": "2026-12-20", "bid_deadline": "2026-12-30", "district": "Lucknow",
              "works": [{"name_english": "CC road and drain", "name_original": "सीसी रोड",
                         "work_types": ["road", "drain"], "from_landmark": "A", "to_landmark": "B",
                         "ward": "Kesarikheda", "locality": "Indira Nagar"},
                        {"name_english": "New sewer", "work_types": ["sewer"], "ward": "12"},
                        {"name_english": "Paint hall", "work_types": ["building"]}]}

    def test_turns_the_model_answer_into_works(self):
        works = load.extraction([("n1", "```json\n" + json.dumps(self.notice) + "\n```")])
        self.assertEqual([(w.tender_id, w.kind, w.ward, w.city) for w in works],
                         [("n1-1", "road", None, "Lucknow"), ("n1-2", "sewer", 12, "Lucknow")])
        self.assertEqual(str(works[0].published), "2026-12-20")
        self.assertIn("indira nagar", works[0].place_names)

    def test_an_answer_that_is_not_json_is_reported_not_guessed(self):
        with self.assertRaisesRegex(ValueError, "n2"):
            load.extraction([("n2", "sorry, I cannot")])


if __name__ == "__main__":
    unittest.main()
