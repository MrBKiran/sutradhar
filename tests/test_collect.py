import json
import unittest

from sutradhar import collect

ANSWER = json.dumps({"data": [{
    "deptname": "PWD", "vch_sender_desig": "अधिशासी अभियन्ता", "dat_ro_date": "20/12/2026",
    "vch_publ_subject": "सड़क निर्माण", "vch_cont_file": "/upload/PublicationRequest/1/a.pdf"}]})


class OfficialPortal(unittest.TestCase):
    def test_sends_the_fields_the_portal_page_sends(self):
        sent = {}

        def post(url, fields):
            sent.update(fields, url=url)
            return ANSWER

        collect.tender_list(43, "01/12/2026", "27/12/2026", post=post)
        self.assertEqual(sent["url"], "https://upidadv.up.gov.in/Home/TenderList")
        self.assertEqual((sent["dist"], sent["fromDate"], sent["ToDate"]),
                         ("43", "01/12/2026", "27/12/2026"))

    def test_returns_full_pdf_links(self):
        rows = collect.tender_list(43, "01/12/2026", "27/12/2026", post=lambda url, fields: ANSWER)
        self.assertEqual(rows[0]["pdf_url"],
                         "https://upidadv.up.gov.in/upload/PublicationRequest/1/a.pdf")
        self.assertEqual(rows[0]["subject"], "सड़क निर्माण")

    def test_a_link_to_another_host_is_refused(self):
        bad = ANSWER.replace("/upload/PublicationRequest/1/a.pdf", "https://other.invalid/a.pdf")
        self.assertEqual(collect.tender_list(43, "a", "b", post=lambda url, fields: bad), [])


if __name__ == "__main__":
    unittest.main()
