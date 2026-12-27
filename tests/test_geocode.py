import tempfile
import unittest
from pathlib import Path

from sutradhar import geocode
from sutradhar.match import find_conflicts
from sutradhar.model import make_work

KANPUR = {"lat": 26.45, "lon": 80.33, "display_name": "Naveen Nagar, Kanpur"}


def conflict(road, pipe):
    works = [make_work(tender_id=t, title=t, city="Kanpur") for t in (road, pipe)]
    return find_conflicts(works)[0]


class Query(unittest.TestCase):
    def test_asks_for_the_shared_locality_only(self):
        found = conflict("CC road at Ramesh Gupta house 117/L/220 Naveen Nagar ward 30",
                         "Sewer line 117/L/220 Naveen Nagar ward 30")
        self.assertEqual(geocode.locality_queries(found), ["Naveen Nagar, Kanpur"])

    def test_a_temple_or_school_is_not_a_locality(self):
        found = conflict("CC road near Shiv Mandir 101/01 ward 3", "Sewer line 101/01 ward 3")
        self.assertEqual(geocode.locality_queries(found), [])

    def test_a_known_area_name_is_a_fallback_under_any_spelling(self):
        found = conflict("CC road Naveen Nagar 117/L/220 ward 30",
                         "Naveen Nagar Kakadev mein sewer line 117/L/220 ward 30")
        self.assertEqual(geocode.locality_queries(found),
                         ["Naveen Nagar, Kanpur", "Kakadeo, Kanpur"])


class Pick(unittest.TestCase):
    def result(self, name, category):
        return {"name": name, "category": category, "lat": "26.47", "lon": "80.29",
                "display_name": name + ", Kanpur"}

    def test_a_shop_or_hospital_with_a_similar_name_is_not_the_locality(self):
        answers = [self.result("Ashok Jalpaan Griha", "amenity"),
                   self.result("Naveen Market", "railway"),
                   self.result("Ashok Nagar Eye Hospital", "amenity")]
        self.assertIsNone(geocode.pick(answers, "Ashok Nagar"))

    def test_a_road_or_station_carrying_the_whole_name_is_accepted(self):
        found = geocode.pick([self.result("Govind Nagar Road", "highway")], "Govind Nagar")
        self.assertEqual((found["lat"], found["matched"]), (26.47, "Govind Nagar Road"))


class Cache(unittest.TestCase):
    def geocoder(self, folder, answer, calls):
        def fetch(query):
            calls.append(query)
            return answer
        return geocode.Geocoder(Path(folder, "cache.json"), fetch=fetch, pause=0)

    def test_each_place_is_asked_for_once(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            self.geocoder(folder, KANPUR, calls).lookup("Naveen Nagar, Kanpur")
            again = self.geocoder(folder, KANPUR, calls).lookup("Naveen Nagar, Kanpur")
            self.assertEqual((again["lat"], len(calls)), (26.45, 1))

    def test_a_point_outside_kanpur_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            elsewhere = {"lat": 28.6, "lon": 77.2, "display_name": "Delhi"}
            self.assertIsNone(self.geocoder(folder, elsewhere, []).lookup("Naveen Nagar, Kanpur"))

    def test_without_a_fetcher_only_the_cache_is_used(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(geocode.Geocoder(Path(folder, "cache.json")).lookup("X Nagar, Kanpur"))


if __name__ == "__main__":
    unittest.main()
