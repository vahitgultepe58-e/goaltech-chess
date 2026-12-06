import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, VERI  # noqa: E402


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_ana_sayfa(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Prenses Ablam", r.get_data(as_text=True))

    def test_api(self):
        v = self.c.get("/api/veri").get_json()
        for anahtar in ("kelimeler", "baglaclar", "phrasal", "edatlar", "ekler", "dilbilgisi", "rehber", "sorular"):
            self.assertTrue(v[anahtar], anahtar)

    def test_kelimeler_gecerli(self):
        idler = set()
        for k in VERI["kelimeler"]:
            self.assertNotIn(k["id"], idler)
            idler.add(k["id"])
            self.assertIn(k["oncelik"], (1, 2, 3))
            self.assertTrue(k["en"] and k["tr"] and k["ornek"])
        self.assertGreater(len(VERI["kelimeler"]), 500)

    def test_sorular_gecerli(self):
        for s in VERI["sorular"]:
            self.assertEqual(len(s["secenekler"]), 5, s["soru"])
            self.assertEqual(len(set(s["secenekler"])), 5, s["soru"])
            self.assertIn(s["cevap"], range(5))
            self.assertTrue(s["aciklama"])


if __name__ == "__main__":
    unittest.main()
