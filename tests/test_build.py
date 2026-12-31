import json
import tempfile
import unittest
from pathlib import Path

from sutradhar import build
from sutradhar.model import make_work

ROAD = "CC road 117/L/220 to 117/L/225 Naveen Nagar ward 30"
SEWER = "Kakadev mein sewer line 117 slash L slash 352 se 117 slash L slash 110 ward 30"


def works():
    return [make_work(tender_id="r", title=ROAD, city="Kanpur", url="https://e.invalid/r",
                      bid_close="2026-10-21"),
            make_work(tender_id="s", title=SEWER, city="Kanpur", url="javascript:alert(1)",
                      bid_close="2026-11-03")]


class Details(unittest.TestCase):
    def test_checked_publish_dates_and_status_are_added_to_the_works(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "d.csv")
            path.write_text("tender_id,published,status\nr,2026-10-12,aoc\n", encoding="utf-8")
            road = build.apply_details(works(), path)[0]
        self.assertEqual((str(road.published), road.status), ("2026-10-12", "aoc"))


class Data(unittest.TestCase):
    def data(self, point=None):
        class Places:
            def lookup(self, query):
                return point if query == "Kakadeo, Kanpur" else None
        return build.data(works(), Places())

    def test_counts_what_was_read_and_found(self):
        self.assertEqual(self.data()["counts"], {"listed": 2, "works": 2, "roads": 1, "lines": 1,
                                                 "conflicts": 1, "placed": 0})

    def test_a_conflict_carries_both_notices(self):
        found = self.data()["conflicts"][0]
        self.assertEqual((found["priority"], found["ward"], found["locality"]),
                         ("high", 30, "Naveen Nagar"))
        self.assertEqual((found["road"]["bid_close"], found["lines"][0]["bid_close"]),
                         ("2026-10-21", "2026-11-03"))

    def test_each_notice_carries_its_house_number_ranges(self):
        found = self.data()["conflicts"][0]
        self.assertEqual(found["road"]["houses"], {"117/L": [220, 225]})
        self.assertEqual(found["lines"][0]["houses"], {"117/L": [110, 352]})

    def test_wards_are_summed_up_for_planning(self):
        self.assertEqual(self.data()["wards"], [{"ward": 30, "locality": "Naveen Nagar", "roads": 1,
                                                 "lines": 1, "conflicts": 1, "strong": 1}])

    def test_listed_rows_are_counted_from_the_files(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in build.LISTINGS:
                Path(folder, name).write_text("tender_id,title_as_listed\na,one\nb,two\n",
                                              encoding="utf-8")
            self.assertEqual(build.count_listed(folder), 4)

    def test_only_web_links_are_passed_to_the_page(self):
        found = self.data()["conflicts"][0]
        self.assertEqual((found["road"]["url"], found["lines"][0]["url"]), ("https://e.invalid/r", ""))

    def test_the_first_locality_with_a_point_places_the_conflict(self):
        found = self.data({"lat": 26.47, "lon": 80.29, "matched": "Kakadeo Station"})
        self.assertEqual(found["conflicts"][0]["point"]["matched"], "Kakadeo Station")
        self.assertEqual(found["counts"]["placed"], 1)

    def test_the_city_ward_map_is_asked_first_with_the_ward_and_the_road_title(self):
        class WardMap:
            def lookup(self, ward, title):
                return {"lat": 26.474, "lon": 80.2902, "matched": "Naveen Nagar"} \
                    if (ward, title) == (30, ROAD) else None

        class Places:
            def lookup(self, query):
                return {"lat": 1, "lon": 1, "matched": "elsewhere"}
        found = build.data(works(), Places(), ward_map=WardMap())
        self.assertEqual(found["conflicts"][0]["point"]["matched"], "Naveen Nagar")

    def test_the_page_data_file_is_a_script_holding_the_json(self):
        with tempfile.TemporaryDirectory() as folder:
            build.write_js(self.data(), Path(folder, "data.js"))
            text = Path(folder, "data.js").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("window.SUTRADHAR = "))
        self.assertEqual(json.loads(text[len("window.SUTRADHAR = "):].rstrip().rstrip(";"))
                         ["counts"]["conflicts"], 1)


if __name__ == "__main__":
    unittest.main()
