import datetime as dt
import unittest

from sutradhar import match as m
from sutradhar.model import make_work


def work(title, close="", tid=None, city="Kanpur", published=""):
    return make_work(tender_id=tid or title[:40], title=title, city=city, authority="",
                     url="https://example.invalid/x", bid_close=close, published=published)


ROAD = "Improvement work of drain and CC road from 117/L/220 to 117/L/225 Ward 30"
SEWER = "Ward 30 Bhawan sankhya 117 slash L slash 352 se 117 slash L slash 110 sewer line"


class Level(unittest.TestCase):
    def only(self, road, pipe):
        conflicts = m.find_conflicts([work(road), work(pipe)])
        return conflicts[0].hits[0].level if conflicts else None

    def test_identical_house_number_is_the_same_address(self):
        self.assertEqual(self.only("CC road from 101/01 Tara Garments Ward 110",
                                   "Pipe line from house no. 101/01 ward 110"), "same address")

    def test_house_ranges_that_cross_are_overlapping_numbers(self):
        self.assertEqual(self.only(ROAD, SEWER), "overlapping house numbers")

    def test_same_named_place_in_the_same_ward(self):
        self.assertEqual(self.only("Road work near Manas Park ward 64",
                                   "Sewer line near Manas Park ward 64"), "same named place")

    def test_nothing_in_common_but_the_ward_is_not_a_conflict(self):
        self.assertIsNone(self.only("Road at Shyam Nagar ward 7", "Sewer line at Nirala Nagar ward 7"))

    def test_different_wards_never_pair(self):
        self.assertIsNone(self.only("CC road from 101/01 ward 5", "Sewer line at 101/01 ward 110"))

    def test_a_missing_ward_needs_the_same_address(self):
        self.assertEqual(self.only("CC lanes from 101/01", "Pipe line 101/01 ward 110"), "same address")
        self.assertIsNone(self.only("Road near Manas Park", "Sewer line near Manas Park ward 64"))

    def test_different_cities_never_pair(self):
        works = [work("CC road 101/01 ward 1", city="Lucknow"), work("Sewer line 101/01 ward 1")]
        self.assertEqual(m.find_conflicts(works), [])

    def test_a_name_used_all_over_the_ward_is_not_evidence(self):
        works = [work(f"Painting road {i} in Sarvodaya Nagar ward 64") for i in range(8)]
        works.append(work("Sewer line in Sarvodaya Nagar ward 64"))
        self.assertEqual(m.find_conflicts(works), [])


class OrderAndPriority(unittest.TestCase):
    def conflict(self, road_close, pipe_close):
        return m.find_conflicts([work(ROAD, road_close), work(SEWER, pipe_close)])[0]

    def test_road_tendered_first_on_the_same_lane_is_high_priority(self):
        found = self.conflict("2026-10-21", "2026-11-03")
        self.assertEqual((found.order, found.priority, found.hits[0].gap_days), ("road first", "high", 13))

    def test_line_tendered_first_on_the_same_lane_is_medium_priority(self):
        found = self.conflict("2026-10-21", "2026-06-29")
        self.assertEqual((found.order, found.priority), ("line first", "medium"))

    def test_missing_date_gives_unknown_order(self):
        self.assertEqual(self.conflict("", "2026-06-29").order, "unknown")

    def test_publish_dates_win_over_closing_dates(self):
        works = [work(ROAD, "2026-10-01", published="2026-09-20"),
                 work(SEWER, "2026-10-05", published="2026-09-01")]
        self.assertEqual(m.find_conflicts(works)[0].order, "line first")

    def test_works_more_than_18_months_apart_are_dropped(self):
        self.assertEqual(m.find_conflicts([work(ROAD, "2024-01-01"), work(SEWER, "2026-06-29")]), [])

    def test_one_conflict_per_road_listing_every_line_work(self):
        works = [work(ROAD, "2026-10-21"), work(SEWER, "2026-11-03", tid="a"),
                 work("117/L/222 ward 30 pipe line", "2026-06-29", tid="b")]
        found = m.find_conflicts(works)
        self.assertEqual((len(found), len(found[0].hits), found[0].priority), (1, 2, "high"))
        self.assertEqual(found[0].hits[0].pipe.tender_id, "a")

    def test_high_priority_comes_first(self):
        works = [work("Road near Manas Park ward 64", "2026-10-01"),
                 work("Sewer line near Manas Park ward 64", "2026-06-01"),
                 work(ROAD, "2026-10-21"), work(SEWER, "2026-11-03")]
        self.assertEqual([c.priority for c in m.find_conflicts(works)], ["high", "low"])


if __name__ == "__main__":
    unittest.main()
