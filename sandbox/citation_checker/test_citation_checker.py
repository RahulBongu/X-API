import unittest

from citation_checker import parse_citations, validate

RECORDS = {
    "R0001": {"url": "https://threadnavigator.com/thread/2117625737792585969"},
    "R0039": {"url": "https://ar5iv.labs.arxiv.org/html/1606.02825"},
}


class TestParse(unittest.TestCase):
    def test_unique_sorted(self):
        self.assertEqual(parse_citations("see [R0039] and [R0001], again [R0039]"), ["R0001", "R0039"])

    def test_ignores_other_brackets(self):
        self.assertEqual(parse_citations("[post 12] [R12] [R0012]"), ["R0012"])

    def test_empty(self):
        self.assertEqual(parse_citations(""), [])


class TestValidate(unittest.TestCase):
    def test_valid_answer(self):
        answer = ("Bregman projection is used [R0039] "
                  "https://ar5iv.labs.arxiv.org/html/1606.02825 and a thread [R0001] "
                  "https://threadnavigator.com/thread/2117625737792585969")
        out = validate(answer, RECORDS)
        self.assertTrue(out["valid"])
        self.assertEqual(out["unknown"], [])
        self.assertEqual(out["url_missing_for"], [])

    def test_unknown_citation(self):
        out = validate("claim [R0999]", RECORDS)
        self.assertEqual(out["unknown"], ["R0999"])
        self.assertFalse(out["valid"])

    def test_url_missing(self):
        out = validate("claim [R0039] with no link", RECORDS)
        self.assertEqual(out["url_missing_for"], ["R0039"])
        self.assertFalse(out["valid"])

    def test_no_citation_is_not_valid(self):
        self.assertFalse(validate("no citations here", RECORDS)["valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
