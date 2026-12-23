import tempfile, os, unittest
from scraper import connect, export, extract, remove, save

HTML = """<a href="mailto:Sales@acme.lk?subject=x">Mail</a> <a href="tel:+94 11 234 5678">Call</a>
<a href="/contact-us">Contact</a> <a href="https://www.linkedin.com/company/acme">in</a>
<p>nimal@acme.lk acmeltd@gmail.com private.person@gmail.com agency@other.com</p>"""


class Tests(unittest.TestCase):
    def test_extract(self):
        found, links = extract(HTML, "https://acme.lk/", "acme.lk")
        self.assertEqual(found, {
            ("role_email", "sales@acme.lk"), ("person_email", "nimal@acme.lk"),
            ("person_email", "acmeltd@gmail.com"), ("phone", "+94112345678"),
            ("social", "https://www.linkedin.com/company/acme")})
        self.assertEqual(links, ["https://acme.lk/contact-us"])

    def test_dedupe_remove_export(self):
        db = connect(":memory:")
        row = ("acme.lk", "phone", "+94112345678", "https://acme.lk/")
        self.assertEqual((save(db, *row), save(db, *row)), (1, 0))
        path = os.path.join(tempfile.mkdtemp(), "o.csv")
        export(db, path)
        self.assertIn("\t+94112345678", open(path, encoding="utf-8-sig").read())
        self.assertEqual((remove(db, "+94112345678"), save(db, *row)), (1, 0))


if __name__ == "__main__":
    unittest.main()
