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
import kk_sorular as S  # noqa: E402
from kk_app import app  # noqa: E402


def yeni_db():
    depo.DB_YOLU = os.path.join(tempfile.mkdtemp(), 'test.db')
    depo.kur()
    O.ek_havuzu_yenile()


class SoruBankasi(unittest.TestCase):
    def test_her_soru_gecerli(self):
        for s in S.BANKA:
            self.assertEqual(len(s['yanlislar']), 3, s['metin'])
            self.assertNotIn(s['dogru'], s['yanlislar'], s['metin'])
            self.assertEqual(len(set(s['yanlislar'])), 3, s['metin'])
        self.assertGreater(S.toplam_bilgi_sayisi(), 2000)

    def test_ayni_metin_farkli_cevap_yok(self):
        """Aynı soru metni (görselsiz) iki farklı doğru cevapla bankada olmamalı."""
        gor = {}
        for s in S.BANKA:
            if s['gorsel'] or s['metin'].startswith('Hangisi'):
                continue
            if s['metin'] in gor:
                self.assertEqual(gor[s['metin']], s['dogru'], s['metin'])
            gor[s['metin']] = s['dogru']

    def test_uretkenler(self):
        import random
        r = random.Random(5)
        for kat, fonks in S.URETKENLER.items():
            for f in fonks:
                for _ in range(200):
                    s = f(r)
                    if s:
                        self.assertNotIn(s['dogru'], s['yanlislar'])
                        self.assertEqual(len(s['yanlislar']), 3)

    def test_gorulen_bilgi_tekrar_gelmez(self):
        import random
        r = random.Random(1)
        gorulen = set()
        for _ in range(400):
            s = S.soru_sec('tarih', gorulen, rng=r)
            self.assertNotIn(s['bilgi'], gorulen)
            gorulen.add(s['bilgi'])

    def test_kategori_bitince_uretken(self):
        gorulen = {s['bilgi'] for s in S.KATEGORI_HAVUZU['tarih']}
        s = S.soru_sec('tarih', gorulen)
        self.assertIsNotNone(s)
        self.assertEqual(s['kaynak'], 'uretken')
        gorulen = {s['bilgi'] for s in S.KATEGORI_HAVUZU['spor']}
        self.assertIsNone(S.soru_sec('spor', gorulen))


class OyunAkisi(unittest.TestCase):
    def setUp(self):
        yeni_db()
        self.a = depo.kullanici(depo.kullanici_ekle('ali', 'x', '🦊'))
        self.b = depo.kullanici(depo.kullanici_ekle('ayse', 'x', '🐼'))

    def oyna(self, mod, cevap_fn, ayar=None):
        o = O.yeni_oyun(self.a, mod, ayar or {'soru_sayisi': 5})
        O.katil(o, self.b)
        if mod == 'takim':
            o['oyuncular'][0]['takim'], o['oyuncular'][1]['takim'] = 'A', 'B'
        t = 1000.0
        self.assertIsNone(O.baslat(o, t))
        for _ in range(500):
            t += 1
            O.ilerlet(o, t)
            if o['durum'] == 'kategori_sec':
                O.kategori_sec(o, o['tur']['secici_id'], o['tur']['secenekler'][0], t)
            if o['durum'] == 'soru':
                for p in o['oyuncular']:
                    secim = cevap_fn(o, p)
                    if secim is not None:
                        O.cevapla(o, p['id'], secim, t)
            if o['durum'] == 'bitti':
                return o
        self.fail('oyun bitmedi')

    def test_klasik(self):
        o = self.oyna('klasik', lambda o, p: o['soru']['dogru'] if p['id'] == self.a['id'] else (o['soru']['dogru'] + 1) % 4)
        self.assertEqual(o['soru_no'], 5)
        self.assertEqual(o['sonuc']['kazananlar'], [self.a['id']])
        self.assertEqual(depo.kullanici(self.a['id'])['galibiyet'], 1)
        self.assertEqual(depo.gorulen_sayisi(self.b['id']), 5)

    def test_tekrar_yok_cok_oyun(self):
        bilgiler = []
        for _ in range(15):
            o = self.oyna('klasik', lambda o, p: 0, {'soru_sayisi': 20})
            bilgiler += [g['bilgi'] for g in o['gecmis']]
        self.assertEqual(len(bilgiler), len(set(bilgiler)))
        self.assertEqual(len(bilgiler), 300)

    def test_hayatta_kalma(self):
        o = self.oyna('hayatta', lambda o, p: o['soru']['dogru'] if p['id'] == self.a['id'] else None)
        self.assertEqual(o['soru_no'], 3)
        self.assertEqual(o['sonuc']['kazananlar'], [self.a['id']])

    def test_yildirim_eksi(self):
        o = self.oyna('yildirim', lambda o, p: (o['soru']['dogru'] + 1) % 4)
        self.assertEqual(o['oyuncular'][0]['puan'], -250)

    def test_kategori(self):
        o = self.oyna('kategori', lambda o, p: o['soru']['dogru'], {'soru_sayisi': 10})
        self.assertEqual(o['soru_no'], 10)
        kat = [g['kategori'] for g in o['gecmis']]
        self.assertEqual(len(set(kat[:3])), 1)

    def test_takim(self):
        o = self.oyna('takim', lambda o, p: o['soru']['dogru'] if p['takim'] == 'B' else None)
        self.assertEqual(o['sonuc']['kazananlar'], [self.b['id']])

    def test_joker(self):
        o = O.yeni_oyun(self.a, 'klasik', {'soru_sayisi': 5})
        O.baslat(o, 0)
        O.ilerlet(o, 5)
        hata, ozel = O.joker(o, self.a['id'], 'yariya', 5)
        self.assertIsNone(hata)
        self.assertNotIn(o['soru']['dogru'], ozel['kaldirilan'])
        self.assertIsNotNone(O.joker(o, self.a['id'], 'yariya', 5)[0])
        self.assertIsNotNone(O.cevapla(o, self.a['id'], ozel['kaldirilan'][0], 5))
        O.joker(o, self.a['id'], 'cift', 5)
        O.cevapla(o, self.a['id'], o['soru']['dogru'], 5)
        self.assertEqual(o['durum'], 'cevap')
        self.assertEqual(o['oyuncular'][0]['puan'], 400)

    def test_gorunum_cevabi_gizler(self):
        o = O.yeni_oyun(self.a, 'klasik')
        O.baslat(o, 0)
        O.ilerlet(o, 5)
        v = O.gorunum(o, self.a['id'], 5)
        self.assertNotIn('dogru', v['soru'])


class Api(unittest.TestCase):
    def setUp(self):
        yeni_db()
        self.c1 = app.test_client()
        self.c2 = app.test_client()

    def test_akis(self):
        j = self.c1.post('/api/kayit', json={'ad': 'veli', 'sifre': '1234'}).get_json()
        self.assertTrue(j['ok'])
        self.assertTrue(j['kullanici']['yonetici'])
        self.assertTrue(self.c1.post('/api/yonetim/kayit-kodu', json={'kod': 'gizli'}).get_json()['ok'])
        self.assertFalse(self.c2.post('/api/kayit', json={'ad': 'can', 'sifre': '1234'}).get_json()['ok'])
        j = self.c2.post('/api/kayit', json={'ad': 'can', 'sifre': '1234', 'kod': 'gizli'}).get_json()
        can_id = j['kullanici']['id']
        o = self.c1.post('/api/oyun', json={'mod': 'klasik', 'ayar': {'soru_sayisi': 5}, 'davetliler': [can_id]}).get_json()['oyun']
        d = self.c2.get('/api/ozet').get_json()
        self.assertEqual(d['davetler'][0]['oyun_id'], o['id'])
        self.assertTrue(self.c2.post(f'/api/oyun/{o["id"]}/katil').get_json()['ok'])
        self.assertFalse(self.c2.post(f'/api/oyun/{o["id"]}/baslat').get_json()['ok'])
        self.assertTrue(self.c1.post(f'/api/oyun/{o["id"]}/baslat').get_json()['ok'])
        j = self.c1.get(f'/api/oyun/{o["id"]}').get_json()
        self.assertEqual(j['oyun']['durum'], 'geri_sayim')
        self.assertTrue(self.c1.get('/api/havuz').get_json()['ok'])
        html = self.c1.get('/').get_data(as_text=True)
        self.assertIn('<base href="/">', html)

    def test_soru_ekle(self):
        self.c1.post('/api/kayit', json={'ad': 'veli', 'sifre': '1234'})
        j = self.c1.post('/api/soru-ekle', json={'metin': 'Veli en çok hangi rengi sever?', 'dogru': 'Yeşil',
                                                  'yanlislar': ['Mavi', 'Sarı', 'Mor']}).get_json()
        self.assertTrue(j['ok'], j)
        j = self.c1.post('/api/soru-ekle', json={'metin': 'Veli en çok hangi rengi sever acaba?', 'dogru': 'Yeşil',
                                                  'yanlislar': ['Mavi', 'Sarı', 'Mor']}).get_json()
        self.assertFalse(j['ok'])
        # yazan kişi kendi sorusunu görmüş sayılır
        self.assertEqual(depo.gorulen_sayisi(1), 1)
        j = self.c1.post('/api/soru-ekle', json={'metin': 'Fransa\'nın başkenti neresidir?', 'dogru': 'Paris',
                                                  'yanlislar': ['Lyon', 'Nice', 'Marsilya']}).get_json()
        self.assertFalse(j['ok'])


if __name__ == '__main__':
    unittest.main()


class YapayZeka(unittest.TestCase):
    def test_uretim_benzerleri_eler(self):
        import kk_yapay_zeka as AI
        yeni_db()
        sahte = [
            {'soru': 'Fransa\'nın başkenti neresidir?', 'dogru': 'Paris', 'yanlislar': ['Lyon', 'Nice', 'Lille']},
            {'soru': 'Kapadokya\'daki yeraltı şehirlerinden en büyüğü hangisidir?', 'dogru': 'Derinkuyu',
             'yanlislar': ['Kaymaklı', 'Özkonak', 'Mazı']},
            {'soru': 'Eksik şıklı soru', 'dogru': 'A', 'yanlislar': ['B']},
        ]
        eski = AI._istek
        AI._istek = lambda *a, **k: sahte
        try:
            self.assertEqual(AI.uret('cografya', 3), 1)
            self.assertEqual(AI.uret('cografya', 3), 0)       # ikinci kez aynı soru eklenmez
        finally:
            AI._istek = eski
        ek = depo.ek_sorular()
        self.assertEqual(len(ek), 1)
        self.assertTrue(ek[0]['bilgi'].startswith('ai:'))
