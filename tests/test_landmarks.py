import unittest

from sutradhar import landmarks as lm


class Ward(unittest.TestCase):
    def test_reads_the_ward_from_common_spellings(self):
        for text, ward in [("road in Ward-64 area", 64), ("line Ward No.06, kanpur", 6),
                           ("Malin Basti, W-05 Kanpur", 5), ("zone-01 ward-32 raipurwa", 32)]:
            self.assertEqual(lm.ward(text), ward, text)

    def test_a_title_naming_two_different_wards_is_left_unstated(self):
        self.assertIsNone(lm.ward("in ward 59 KANPUR from house 101/01, In ward no 110, KANPUR"))

    def test_zone_number_is_not_a_ward(self):
        self.assertIsNone(lm.ward("work under Zone-5 in Sakera State"))


class Houses(unittest.TestCase):
    def test_splits_block_and_number(self):
        self.assertEqual(lm.houses("from house no. 101/01 to house no. 101/17"),
                         {("101", 1), ("101", 17)})

    def test_keeps_the_block_letter(self):
        self.assertEqual(lm.houses("from 117/L/220 to 117/L/225"), {("117/L", 220), ("117/L", 225)})

    def test_reads_the_word_slash_used_in_some_titles(self):
        self.assertEqual(lm.houses("Bhawan sankhya 117 slash L slash 352 se"), {("117/L", 352)})

    def test_reads_letter_block_and_spaced_formats(self):
        self.assertEqual(lm.houses("H.No. R/857 and house no 124 u 120"), {("R", 857), ("124U", 120)})

    def test_financial_years_and_road_shorthand_are_not_houses(self):
        self.assertEqual(lm.houses("tender 6/2025-26 for I/L tiles in 2025/26"), set())


class Places(unittest.TestCase):
    def test_spelling_variants_give_the_same_place(self):
        self.assertEqual(lm.places("Sarwodaya Nagar mein"), lm.places("in Sarvodaya Nagar"))

    def test_city_and_ward_words_are_not_places(self):
        self.assertEqual(lm.places("sewer line in ward 13 Kanpur Nagar"), set())


class Kind(unittest.TestCase):
    def test_sewer_line_work(self):
        self.assertEqual(lm.kind("Laying of 300 mm dia Sewar line 60 Meter"), "sewer")
        self.assertEqual(lm.kind("250 MM vyaas ki sewer line daalne ka karya"), "sewer")

    def test_water_pipe_work(self):
        self.assertEqual(lm.kind("Replacement of 110 mm dia P.V.C. Pipe Line 150 Mtr"), "water")

    def test_road_surface_work(self):
        self.assertEqual(lm.kind("Improvement work of drain and CC road"), "road")
        self.assertEqual(lm.kind("interlocking tiles work in lane"), "road")
        self.assertEqual(lm.kind("Const. work of Internal lanes by C.C. from H No. 101/39"), "road")

    def test_work_that_digs_no_line_and_lays_no_road_is_ignored(self):
        self.assertIsNone(lm.kind("Repair of submersible pump at tubewell"))
        self.assertIsNone(lm.kind("Painting of community centre"))


class NotRoadSurfacing(unittest.TestCase):
    def test_street_lighting_on_a_road_is_not_road_work(self):
        self.assertIsNone(lm.kind("S/F of 80 Nos. LED Street Light Fitting at Kalpi Road"))

    def test_rcc_drain_is_not_a_cc_road(self):
        self.assertIsNone(lm.kind("Imp. R.C.C.Nali from Saket nagar to wendy xing"))


if __name__ == "__main__":
    unittest.main()
