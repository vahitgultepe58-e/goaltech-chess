import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.mkdtemp()
os.environ['YARISMA_DB'] = os.path.join(_tmp, 'test.db')
os.environ['YARISMA_SECRET'] = 'test'

import kk_depo as depo  # noqa: E402
import kk_oyun as O  # noqa: E402
import kk_depo as depo  # noqa: E402
import kk_oyun as O  # noqa: E402
import kk_sorular as S  # noqa: E402
from kk_app import app  # noqa: E402


def yeni_db():
    depo.DB_YOLU = os.path.join(tempfile.mkdtemp(), 'test.db')
    depo.kur()
    O.ek_havuzu_yenile()


class SoruBankasi(unittest.TestCase):
    def test_banka(self):
        self.assertGreater(len(S.BANKA), 250)
        self.assertEqual(len({s['bilgi'] for s in S.BANKA}), len(S.BANKA), 'tekrarlanan soru var')
        for s in S.BANKA:
            self.assertIn(s['kategori'], S.KATEGORILER)
            self.assertTrue(s['cevap'] and len(s['cevap']) <= 45, s['metin'])
        futbol = [s for s in S.BANKA if s['kategori'] == 'futbol']
        self.assertGreater(len(futbol), 80)

    def test_cevap_karsilastirma(self):
        s = {'cevap': 'Sheffield FC', 'kabul': ['Sheffield']}
        for y in ['sheffield fc', 'SHEFFİELD', 'Sheffield F.C.', 'sheffeld fc']:
            self.assertTrue(S.cevap_ayni_mi(y, s), y)
        for y in ['Notts County', 'Arsenal', 'FC']:
            self.assertFalse(S.cevap_ayni_mi(y, s), y)
        # benzer ama farklı şeyler yalan olarak kabul edilmeli
        for y, a in [('Albanya', 'Almanya'), ('Avustralya', 'Avusturya'), ('Kuzey Kore', 'Güney Kore'), ('45', '38')]:
            self.assertFalse(S.cevap_ayni_mi(y, {'cevap': a, 'kabul': []}), y)
        for s in S.BANKA:   # kabul listesindeki her yazım gerçekten doğru sayılmalı, cevabın kendisi de
            self.assertTrue(S.cevap_ayni_mi(s['cevap'], s))

    def test_secim_gorulenleri_atlar(self):
        gorulen = {s['bilgi'] for s in S.BANKA[:-5]}
        secilen = S.soru_sec(10, gorulen)
        self.assertEqual(len(secilen), 5)
        self.assertTrue(all(s['bilgi'] not in gorulen for s in secilen))


class Oyun(unittest.TestCase):
    def setUp(self):
        yeni_db()
        self.k = [depo.kullanici(depo.kullanici_ekle(ad, 'x', '🦊')) for ad in ('Vahit', 'Ahmet', 'Ayse')]

    def kur(self, tur=3):
        o = O.yeni_oyun(self.k[0], {'tur': tur})
        for k in self.k[1:]:
            self.assertIsNone(O.katil(o, k))
        self.assertIsNone(O.baslat(o, simdi=0))
        return o

    def test_tur_akisi_ve_puan(self):
        o = self.kur()
        a, b, c = (k['id'] for k in self.k)
        s = o['sorular'][0]
        self.assertEqual(O.yalan_yaz(o, a, s['cevap'], simdi=1), 'Bu doğru cevap, yalan yaz!')
        self.assertIsNone(O.yalan_yaz(o, a, 'yalan bir', simdi=1))
        self.assertIsNone(O.yalan_yaz(o, b, 'Yalan bir!', simdi=1))   # aynı yalan: birleşir
        self.assertEqual(o['durum'], 'yalan')
        self.assertIsNone(O.yalan_yaz(o, c, 'başka yalan', simdi=2))
        self.assertEqual(o['durum'], 'secim')
        self.assertEqual(len(o['secenekler']), 3)
        g = O.gorunum(o, a, simdi=2)
        self.assertNotIn('cevap', g)
        self.assertTrue(any(x['benim'] for x in g['secenekler']))
        ortak = next(x for x in o['secenekler'] if a in x['sahipler'])
        dogru = next(x for x in o['secenekler'] if x['dogru'])
        cnin = next(x for x in o['secenekler'] if c in x['sahipler'])
        self.assertEqual(O.sec(o, a, ortak['id'], simdi=3), 'Kendi yalanını seçemezsin!')
        O.sec(o, a, dogru['id'], simdi=3)
        O.sec(o, b, cnin['id'], simdi=3)
        O.sec(o, c, ortak['id'], simdi=3)
        self.assertEqual(o['durum'], 'sonuc')
        puan = {p['id']: p['puan'] for p in o['oyuncular']}
        self.assertEqual(puan, {a: 1500, b: 500, c: 500})
        # tekrar engeli: herkes ilk soruyu görmüş sayılır
        self.assertIn(s['bilgi'], depo.gorulen_bilgiler([c]))
        for k in self.k:
            O.devam(o, k['id'], simdi=4)
        self.assertEqual((o['durum'], o['tur_no']), ('yalan', 1))

    def test_durtme(self):
        o = self.kur()
        a, b, c = (k['id'] for k in self.k)
        self.assertEqual(O.durt(o, a, b, simdi=1), 'Önce kendi hamleni yap!')
        O.yalan_yaz(o, a, 'uydurma bir şey', simdi=1)
        self.assertIsNone(O.durt(o, a, b, simdi=2))
        self.assertEqual(O.durt(o, a, b, simdi=3), 'Biraz bekle, az önce dürttün.')
        self.assertEqual(len(O.gorunum(o, b, simdi=3)['durtmeler']), 1)
        self.assertEqual(O.gorunum(o, c, simdi=3)['durtmeler'], [])
        self.assertIsNone(O.durt(o, a, b, simdi=11))

    def test_son_tur_iki_kat_ve_zaman_asimi(self):
        o = self.kur(tur=3)
        t = 0
        for _ in range(2):
            t += 1000
            O.ilerlet(o, simdi=t)          # kimse yazmadı: süre doldu
        while o['durum'] != 'yalan' or o['tur_no'] != 2:
            t += 1000
            O.ilerlet(o, simdi=t)
        a, b, c = (k['id'] for k in self.k)
        O.yalan_yaz(o, a, 'xyz uydurma', simdi=t)
        O.yalan_yaz(o, b, 'qwe uydurma', simdi=t)
        O.yalan_yaz(o, c, 'asd uydurma', simdi=t)
        dogru = next(x for x in o['secenekler'] if x['dogru'])
        for k in self.k:
            O.sec(o, k['id'], dogru['id'], simdi=t)
        self.assertEqual({p['puan'] for p in o['oyuncular']}, {2000})
        O.ilerlet(o, simdi=t + 1000)
        self.assertEqual(o['durum'], 'bitti')
        self.assertEqual(len(o['sonuc']['kazananlar']), 3)
        self.assertEqual(depo.kullanici(a)['oyun'], 1)

    def test_bir_sonraki_oyunda_ayni_soru_gelmez(self):
        o1 = self.kur(tur=3)
        t = 0
        while o1['durum'] != 'bitti':
            t += 1000
            O.ilerlet(o1, simdi=t)
        ilk = {s['bilgi'] for s in o1['sorular']}
        o2 = self.kur(tur=5)
        self.assertFalse(ilk & {s['bilgi'] for s in o2['sorular']})


class Api(unittest.TestCase):
    def setUp(self):
        yeni_db()
        self.c1, self.c2 = app.test_client(), app.test_client()

    def test_uctan_uca(self):
        r = self.c1.post('/api/kayit', json={'ad': 'Vahit', 'sifre': '1234'}).get_json()
        self.assertTrue(r['ok'], r)
        r = self.c2.post('/api/kayit', json={'ad': 'Ali', 'sifre': '1234'}).get_json()
        ali = r['kullanici']['id']
        o = self.c1.post('/api/oyun', json={'ayar': {'tur': 3}, 'davetliler': [ali]}).get_json()['oyun']
        self.assertEqual(len(self.c2.get('/api/ozet').get_json()['davetler']), 1)
        self.assertTrue(self.c2.post(f"/api/oyun/{o['id']}/katil").get_json()['ok'])
        g = self.c1.post(f"/api/oyun/{o['id']}/baslat").get_json()
        self.assertEqual(g['oyun']['durum'], 'yalan', g)
        self.assertTrue(self.c1.post(f"/api/oyun/{o['id']}/yalan", json={'metin': 'zırva'}).get_json()['ok'])
        g = self.c2.post(f"/api/oyun/{o['id']}/yalan", json={'metin': 'saçma'}).get_json()['oyun']
        self.assertEqual(g['durum'], 'secim')
        r = self.c1.post('/api/soru-ekle', json={'metin': 'Vahit ilk kez hangi şehirde deniz gördü?',
                                                 'cevap': 'Trabzon'}).get_json()
        self.assertTrue(r['ok'], r)
        self.assertTrue(self.c1.get('/api/havuz').get_json()['ok'])


if __name__ == '__main__':
    unittest.main()
