import json
import math
import unittest
from pathlib import Path

from sutradhar import wardmap

FILE = Path(__file__).resolve().parent.parent / "data" / "ward_map.json"
SHEET = json.loads(FILE.read_text(encoding="utf-8"))


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 110800, (a[1] - b[1]) * 99700)


class Fit(unittest.TestCase):
    def test_each_crossing_is_found_from_the_others_within_100_metres(self):
        points = SHEET["control_points"]
        for left_out in points:
            place = wardmap.fit([p for p in points if p is not left_out])
            miss = metres(place(left_out["x"], left_out["y"]), (left_out["lat"], left_out["lon"]))
            self.assertLess(miss, 100, left_out["name"])


class Lookup(unittest.TestCase):
    def setUp(self):
        self.map = wardmap.WardMap(FILE)

    def test_a_named_place_gets_a_point_its_label_and_how_exact_it_is(self):
        point = self.map.lookup(30, "CC road, 117/L/220, Mohalla L Block Naveen Nagar, Ward 30")
        self.assertEqual((point["matched"], point["precision"]), ("Naveen Nagar", "locality"))
        self.assertLess(metres((point["lat"], point["lon"]), (26.4740, 80.2902)), 50)

    def test_the_same_name_in_another_ward_is_another_place(self):
        title = "Road in New Azad Nagar from Indira Nagar main road"
        south, north = self.map.lookup(46, title), self.map.lookup(17, title)
        self.assertGreater(metres((south["lat"], south["lon"]), (north["lat"], north["lon"])), 10000)

    def test_a_ward_name_alone_does_not_place_a_work_in_the_mohalla_of_that_name(self):
        self.assertIsNone(self.map.lookup(30, "CC road under Zone 6 Ward 30 Ambedkar Nagar"))

    def test_a_place_the_map_does_not_name_stays_off_it(self):
        self.assertIsNone(self.map.lookup(50, "Road in Shatabdi Nagar Phase-2 Ward-50 Panki"))
        self.assertIsNone(self.map.lookup(None, "Road in Naveen Nagar"))

    def test_every_place_is_in_kanpur_and_says_how_exact_it_is(self):
        for row in SHEET["places"]:
            point = self.map.lookup(row["ward"], row["named"])
            self.assertIn(point["precision"], ("block", "locality", "ward"))
            self.assertTrue(26.38 < point["lat"] < 26.53 and 80.20 < point["lon"] < 80.40, row)


if __name__ == "__main__":
    unittest.main()
