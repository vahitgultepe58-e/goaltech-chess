"""Oyun akışı.

Oyun durumu tek bir JSON belgesidir ve her istek geldiğinde `ilerlet` ile zamana göre ilerletilir
(arka plan iş parçacığı gerekmez; PythonAnywhere gibi ortamlarda da çalışır).

Durumlar: lobi -> geri_sayim -> [kategori_sec] -> soru -> cevap -> ... -> bitti
"""
import random
import secrets
import string
import threading
import time

import kk_depo as depo
import kk_sorular as S

MODLAR = {
    'klasik': {'ad': 'Klasik', 'simge': '🎯',
               'aciklama': 'Herkese aynı sorular. Doğru ve hızlı cevap daha çok puan getirir.'},
    'kategori': {'ad': 'Kategori Savaşı', 'simge': '🗂️',
                 'aciklama': 'Sırayla biri 3 kategoriden birini seçer, o kategoriden 3 soru gelir.'},
    'yildirim': {'ad': 'Yıldırım', 'simge': '⚡',
                 'aciklama': 'Kısa süre, hızlı tempo. Yanlış cevap 50 puan götürür.'},
    'hayatta': {'ad': 'Hayatta Kalma', 'simge': '❤️',
                'aciklama': 'Herkesin 3 canı var. Yanlış ya da boş cevap can götürür; son kalan kazanır.'},
    'takim': {'ad': 'Takım Maçı', 'simge': '🤝',
              'aciklama': 'İki takım (Mavi - Kırmızı). Takım arkadaşlarının puanları toplanır.'},
}
SORU_SAYILARI = (5, 10, 15, 20, 30, 50)
SURELER = (8, 10, 15, 20, 30)
GERI_SAYIM = 3
GOSTERIM = 4            # cevap ekranı süresi (sn)
KATEGORI_SECIM = 12
EK_SURE = 10
HAYATTA_CAN = 3
HAYATTA_EN_FAZLA = 60
MAKS_OYUNCU = 8

_ek_onbellek = {'zaman': 0, 'liste': []}
_ek_kilit = threading.Lock()


def ek_havuz():
    """Veritabanındaki arkadaş/yapay zekâ soruları (30 sn önbellekli)."""
    with _ek_kilit:
        if time.time() - _ek_onbellek['zaman'] > 30:
            _ek_onbellek['liste'] = depo.ek_sorular()
            _ek_onbellek['zaman'] = time.time()
        return _ek_onbellek['liste']


def ek_havuzu_yenile():
    with _ek_kilit:
        _ek_onbellek['zaman'] = 0


def _kod():
    return ''.join(secrets.choice(string.ascii_uppercase.replace('O', '').replace('I', '') + '23456789') for _ in range(6))


def yeni_oyun(kurucu, mod='klasik', ayar=None):
    ayar = ayar or {}
    oyun = {
        'id': _kod(), 'kurucu_id': kurucu['id'], 'mod': mod if mod in MODLAR else 'klasik',
        'durum': 'lobi', 'olusturma': time.time(),
        'ayar': {'soru_sayisi': 10, 'sure': 15, 'kategoriler': list(S.VARSAYILAN_KATEGORILER), 'jokerler': True},
        'oyuncular': [], 'soru_no': 0, 'soru': None, 'cevaplar': {}, 'ozel': {},
        'kullanilan': [], 'gecmis': [], 'tur': None, 'sonraki': None, 'soru_bas': None, 'soru_bitis': None,
        'sonuc': None, 'mesaj': None,
    }
    ayar_guncelle(oyun, ayar)
    katil(oyun, kurucu)
    return oyun


def ayar_guncelle(oyun, ayar):
    a = oyun['ayar']
    if 'mod' in ayar and ayar['mod'] in MODLAR:
        oyun['mod'] = ayar['mod']
    if ayar.get('soru_sayisi') in SORU_SAYILARI:
        a['soru_sayisi'] = ayar['soru_sayisi']
    if ayar.get('sure') in SURELER:
        a['sure'] = ayar['sure']
    if isinstance(ayar.get('kategoriler'), list):
        k = [x for x in ayar['kategoriler'] if x in S.KATEGORILER]
        if k:
            a['kategoriler'] = k
    if 'jokerler' in ayar:
        a['jokerler'] = bool(ayar['jokerler'])
    if oyun['mod'] == 'takim':
        _takimlari_dengele(oyun)
    else:
        for p in oyun['oyuncular']:
            p['takim'] = None


def _takimlari_dengele(oyun):
    for i, p in enumerate(oyun['oyuncular']):
        if p.get('takim') not in ('A', 'B'):
            a = sum(1 for x in oyun['oyuncular'] if x.get('takim') == 'A')
            b = sum(1 for x in oyun['oyuncular'] if x.get('takim') == 'B')
            p['takim'] = 'A' if a <= b else 'B'


def katil(oyun, k):
    if any(p['id'] == k['id'] for p in oyun['oyuncular']):
        for p in oyun['oyuncular']:
            if p['id'] == k['id']:
                p['ayrildi'] = False
        return True, None
    if oyun['durum'] != 'lobi':
        return False, 'Oyun başladı, artık katılamazsın.'
    if len(oyun['oyuncular']) >= MAKS_OYUNCU:
        return False, 'Oyun dolu.'
    oyun['oyuncular'].append({
        'id': k['id'], 'ad': k['ad'], 'avatar': k.get('avatar') or '🦊', 'takim': None,
        'puan': 0, 'can': HAYATTA_CAN, 'dogru': 0, 'yanlis': 0, 'seri': 0, 'en_seri': 0,
        'joker': {'yariya': 1, 'sure': 1, 'cift': 1}, 'elendi': False, 'elenme_sirasi': None, 'ayrildi': False,
    })
    if oyun['mod'] == 'takim':
        _takimlari_dengele(oyun)
    return True, None


def ayril(oyun, kid):
    if oyun['durum'] == 'lobi':
        oyun['oyuncular'] = [p for p in oyun['oyuncular'] if p['id'] != kid]
        if oyun['oyuncular'] and oyun['kurucu_id'] == kid:
            oyun['kurucu_id'] = oyun['oyuncular'][0]['id']
        if not oyun['oyuncular']:
            oyun['durum'] = 'bitti'
            oyun['sonuc'] = {'iptal': True}
        return
    for p in oyun['oyuncular']:
        if p['id'] == kid:
            p['ayrildi'] = True
    if all(p['ayrildi'] for p in oyun['oyuncular']):
        oyun['durum'] = 'bitti'
        oyun['sonuc'] = {'iptal': True}


def takim_degistir(oyun, kid):
    for p in oyun['oyuncular']:
        if p['id'] == kid and oyun['mod'] == 'takim':
            p['takim'] = 'B' if p['takim'] == 'A' else 'A'


def baslat(oyun, simdi=None):
    simdi = time.time() if simdi is None else simdi
    if oyun['durum'] != 'lobi':
        return 'Oyun zaten başladı.'
    if oyun['mod'] == 'takim':
        takimlar = {p['takim'] for p in oyun['oyuncular']}
        if len(oyun['oyuncular']) < 2 or takimlar != {'A', 'B'}:
            return 'Takım maçı için her takımda en az bir oyuncu olmalı.'
    oyun['durum'] = 'geri_sayim'
    oyun['sonraki'] = simdi + GERI_SAYIM
    oyun['baslangic'] = simdi
    return None


# ------------------------------------------------------------------------------------------------
def _aktifler(oyun):
    """Cevap vermesi beklenen oyuncular."""
    return [p for p in oyun['oyuncular'] if not p['ayrildi'] and not p['elendi']]


def _sure(oyun):
    return 7 if oyun['mod'] == 'yildirim' and oyun['ayar']['sure'] > 10 else oyun['ayar']['sure']


def _hedef_soru(oyun):
    return HAYATTA_EN_FAZLA if oyun['mod'] == 'hayatta' else oyun['ayar']['soru_sayisi']


def _soru_getir(oyun, kategori, rng):
    """Oyundaki herkesin daha önce görmediği bir soru seç."""
    ids = [p['id'] for p in oyun['oyuncular']]
    gorulen = depo.gorulen_bilgiler(ids)
    return S.soru_sec(kategori, gorulen, ek_havuz(), rng=rng, kullanilan=oyun['kullanilan'],
                      devre_disi=depo.devre_disi_bilgiler())


def _yeni_soru(oyun, simdi, kategori=None):
    rng = random.Random()
    kategoriler = list(oyun['ayar']['kategoriler'])
    if kategori is None:
        # Kategorileri dengeli dağıt: en az sorulmuş kategoriden başla
        sayac = {k: 0 for k in kategoriler}
        for g in oyun['gecmis']:
            if g['kategori'] in sayac:
                sayac[g['kategori']] += 1
        rng.shuffle(kategoriler)
        kategoriler.sort(key=lambda k: sayac[k])
        # son sorunun kategorisini hemen tekrar etme
        if len(kategoriler) > 1 and oyun['gecmis'] and kategoriler[0] == oyun['gecmis'][-1]['kategori']:
            kategoriler.append(kategoriler.pop(0))
    else:
        kategoriler = [kategori] + [k for k in kategoriler if k != kategori]
    s = None
    for k in kategoriler:
        s = _soru_getir(oyun, k, rng)
        if s:
            break
    if not s:
        for k in S.KATEGORILER:          # seçilenler bittiyse diğer kategorilere bak
            s = _soru_getir(oyun, k, rng)
            if s:
                break
    if not s:
        oyun['mesaj'] = 'Görmediğiniz soru kalmadı! Yönetim panelinden yeni soru üretebilirsiniz.'
        _bitir(oyun)
        return
    secenekler = [s['dogru']] + list(s['yanlislar'])
    rng.shuffle(secenekler)
    oyun['soru'] = {
        'id': s['id'], 'bilgi': s['bilgi'], 'kategori': s['kategori'], 'metin': s['metin'],
        'gorsel': s.get('gorsel'), 'secenekler': secenekler, 'dogru': secenekler.index(s['dogru']),
        'kaynak': s.get('kaynak', 'banka'),
    }
    oyun['kullanilan'].append(s['bilgi'])
    oyun['soru_no'] += 1
    oyun['cevaplar'] = {}
    oyun['ozel'] = {}
    oyun['soru_bas'] = simdi
    oyun['soru_bitis'] = simdi + _sure(oyun)
    oyun['durum'] = 'soru'


def _kisisel_bitis(oyun, kid):
    return oyun['soru_bitis'] + oyun['ozel'].get(str(kid), {}).get('ek', 0)


def _soru_bitti_mi(oyun, simdi):
    aktif = _aktifler(oyun)
    if aktif and all(str(p['id']) in oyun['cevaplar'] for p in aktif):
        return True
    son = max([_kisisel_bitis(oyun, p['id']) for p in aktif] or [oyun['soru_bitis']])
    return simdi >= son


def cevapla(oyun, kid, secim, simdi=None):
    simdi = time.time() if simdi is None else simdi
    ilerlet(oyun, simdi)
    if oyun['durum'] != 'soru':
        return 'Bu soru için süre doldu.'
    p = _oyuncu(oyun, kid)
    if not p or p['elendi'] or p['ayrildi']:
        return 'Bu soruya cevap veremezsin.'
    if str(kid) in oyun['cevaplar']:
        return 'Zaten cevap verdin.'
    if not isinstance(secim, int) or not 0 <= secim < len(oyun['soru']['secenekler']):
        return 'Geçersiz seçim.'
    if secim in oyun['ozel'].get(str(kid), {}).get('kaldirilan', []):
        return 'Bu şık elendi.'
    if simdi > _kisisel_bitis(oyun, kid) + 0.5:
        return 'Süre doldu.'
    oyun['cevaplar'][str(kid)] = {'secim': secim, 'zaman': simdi}
    ilerlet(oyun, simdi)
    return None


def joker(oyun, kid, tur, simdi=None):
    simdi = time.time() if simdi is None else simdi
    ilerlet(oyun, simdi)
    if not oyun['ayar']['jokerler']:
        return 'Bu oyunda joker kapalı.', None
    if oyun['durum'] != 'soru':
        return 'Joker yalnızca soru sırasında kullanılır.', None
    p = _oyuncu(oyun, kid)
    if not p or p['elendi'] or p['ayrildi'] or str(kid) in oyun['cevaplar']:
        return 'Şu an joker kullanamazsın.', None
    if p['joker'].get(tur, 0) <= 0:
        return 'Bu jokeri zaten kullandın.', None
    ozel = oyun['ozel'].setdefault(str(kid), {})
    if tur == 'yariya':
        yanlis = [i for i in range(len(oyun['soru']['secenekler'])) if i != oyun['soru']['dogru']]
        ozel['kaldirilan'] = random.sample(yanlis, 2)
    elif tur == 'sure':
        ozel['ek'] = EK_SURE
    elif tur == 'cift':
        ozel['cift'] = True
    else:
        return 'Bilinmeyen joker.', None
    p['joker'][tur] -= 1
    return None, ozel


def kategori_sec(oyun, kid, kategori, simdi=None):
    simdi = time.time() if simdi is None else simdi
    ilerlet(oyun, simdi)
    if oyun['durum'] != 'kategori_sec':
        return 'Şu an kategori seçimi yok.'
    if oyun['tur']['secici_id'] != kid:
        return 'Seçim sırası sende değil.'
    if kategori not in oyun['tur']['secenekler']:
        return 'Geçersiz kategori.'
    _kategori_uygula(oyun, kategori, simdi)
    return None


def _kategori_uygula(oyun, kategori, simdi):
    oyun['tur']['kategori'] = kategori
    oyun['tur']['kalan'] = 2              # bu soru + 2 soru daha = 3 soru
    _yeni_soru(oyun, simdi, kategori)


def _oyuncu(oyun, kid):
    return next((p for p in oyun['oyuncular'] if p['id'] == kid), None)


def _puanla(oyun, simdi):
    """Soru kapandı: puanları hesapla, görülen soruları ve istatistikleri kaydet."""
    s = oyun['soru']
    sure = _sure(oyun)
    ozet = {'kategori': s['kategori'], 'metin': s['metin'], 'dogru': s['secenekler'][s['dogru']],
            'bilgi': s['bilgi'], 'sonuclar': {}}
    gorulen_kayit = []
    elenen_bu_tur = []
    for p in oyun['oyuncular']:
        if p['ayrildi']:
            continue
        c = oyun['cevaplar'].get(str(p['id']))
        ozel = oyun['ozel'].get(str(p['id']), {})
        verilen = s['secenekler'][c['secim']] if c else None
        if p['elendi']:
            gorulen_kayit.append((p['id'], s['bilgi'], s['id'], s['kategori'], s['metin'],
                                  s['secenekler'][s['dogru']], None, None))
            continue
        dogru = bool(c and c['secim'] == s['dogru'])
        kazanc = 0
        if dogru:
            bitis = oyun['soru_bitis'] + ozel.get('ek', 0)
            oran = max(0.0, min(1.0, (bitis - c['zaman']) / (sure + ozel.get('ek', 0))))
            kazanc = 100 + round(100 * oran)
            p['seri'] += 1
            p['en_seri'] = max(p['en_seri'], p['seri'])
            if p['seri'] >= 3:
                kazanc += 20 * (min(p['seri'], 6) - 2)
            p['dogru'] += 1
        else:
            p['seri'] = 0
            p['yanlis'] += 1
            if oyun['mod'] == 'yildirim' and c:
                kazanc = -50
            if oyun['mod'] == 'hayatta':
                p['can'] -= 1
                if p['can'] <= 0:
                    p['elendi'] = True
                    elenen_bu_tur.append(p)
        if ozel.get('cift'):
            kazanc *= 2
        p['puan'] += kazanc
        ozet['sonuclar'][str(p['id'])] = {'verilen': verilen, 'dogru': dogru, 'kazanc': kazanc,
                                          'sure': round(c['zaman'] - oyun['soru_bas'], 1) if c else None}
        gorulen_kayit.append((p['id'], s['bilgi'], s['id'], s['kategori'], s['metin'],
                              s['secenekler'][s['dogru']], verilen, 1 if dogru else 0))
        depo.istatistik_ekle(p['id'], s['kategori'], dogru)
    sira = sum(1 for p in oyun['oyuncular'] if p['elenme_sirasi'] is not None)
    for p in elenen_bu_tur:
        p['elenme_sirasi'] = sira + 1
    depo.gorulen_ekle(gorulen_kayit)
    oyun['gecmis'].append(ozet)


def _bitti_mi(oyun):
    if oyun['mod'] == 'hayatta':
        kalan = [p for p in oyun['oyuncular'] if not p['elendi'] and not p['ayrildi']]
        oynayan = [p for p in oyun['oyuncular'] if not p['ayrildi']]
        if len(oynayan) > 1 and len(kalan) <= 1:
            return True
        if not kalan:
            return True
    if all(p['ayrildi'] for p in oyun['oyuncular']):
        return True
    return oyun['soru_no'] >= _hedef_soru(oyun)


def siralama(oyun):
    """Oyuncuları sıralar; takım modunda takım puanlarını da döndürür."""
    oyuncular = [p for p in oyun['oyuncular']]
    if oyun['mod'] == 'hayatta':
        anahtar = lambda p: (0 if not p['elendi'] else 1, -(p['elenme_sirasi'] or 0), -p['puan'])  # noqa: E731
    else:
        anahtar = lambda p: (-p['puan'], -p['dogru'])  # noqa: E731
    oyuncular.sort(key=anahtar)
    takimlar = None
    if oyun['mod'] == 'takim':
        takimlar = {t: sum(p['puan'] for p in oyun['oyuncular'] if p['takim'] == t) for t in ('A', 'B')}
    return oyuncular, takimlar


def _bitir(oyun):
    oyun['durum'] = 'bitti'
    oyun['soru'] = oyun.get('soru')
    oyuncular, takimlar = siralama(oyun)
    kazananlar = []
    if takimlar:
        if takimlar['A'] != takimlar['B']:
            t = 'A' if takimlar['A'] > takimlar['B'] else 'B'
            kazananlar = [p['id'] for p in oyun['oyuncular'] if p['takim'] == t]
    elif oyuncular:
        ilk = oyuncular[0]
        if oyun['mod'] == 'hayatta':
            kazananlar = [p['id'] for p in oyuncular if (p['elendi'], p['elenme_sirasi'], p['puan']) ==
                          (ilk['elendi'], ilk['elenme_sirasi'], ilk['puan'])]
        else:
            kazananlar = [p['id'] for p in oyuncular if p['puan'] == ilk['puan']]
    if len(oyun['oyuncular']) < 2:
        kazananlar = []                # tek kişilik antrenmanda galibiyet sayılmaz
    oyun['sonuc'] = {'kazananlar': kazananlar, 'takimlar': takimlar}
    for p in oyun['oyuncular']:
        k = depo.kullanici(p['id'])
        if not k:
            continue
        depo.kullanici_guncelle(
            p['id'], oyun=k['oyun'] + 1, galibiyet=k['galibiyet'] + (1 if p['id'] in kazananlar else 0),
            toplam_puan=k['toplam_puan'] + max(0, p['puan']), dogru=k['dogru'] + p['dogru'],
            yanlis=k['yanlis'] + p['yanlis'], en_uzun_seri=max(k['en_uzun_seri'], p['en_seri']))


def _kategori_turu(oyun, simdi):
    oynayan = [p for p in oyun['oyuncular'] if not p['ayrildi']]
    tur_no = (oyun['tur'] or {}).get('no', -1) + 1
    secici = oynayan[tur_no % len(oynayan)]
    rng = random.Random()
    havuz = list(oyun['ayar']['kategoriler'])
    if len(havuz) < 3:
        havuz += [k for k in S.VARSAYILAN_KATEGORILER if k not in havuz]
    oyun['tur'] = {'no': tur_no, 'secici_id': secici['id'], 'secenekler': rng.sample(havuz, 3),
                   'kategori': None, 'kalan': 0}
    oyun['durum'] = 'kategori_sec'
    oyun['sonraki'] = simdi + KATEGORI_SECIM


def ilerlet(oyun, simdi=None):
    """Zamana bağlı geçişleri uygula. Birkaç adım birden atlanabilir."""
    simdi = time.time() if simdi is None else simdi
    for _ in range(10):
        d = oyun['durum']
        if d == 'geri_sayim' and simdi >= oyun['sonraki']:
            if oyun['mod'] == 'kategori':
                _kategori_turu(oyun, simdi)
            else:
                _yeni_soru(oyun, simdi)
        elif d == 'kategori_sec' and simdi >= oyun['sonraki']:
            _kategori_uygula(oyun, random.choice(oyun['tur']['secenekler']), simdi)
        elif d == 'soru' and _soru_bitti_mi(oyun, simdi):
            _puanla(oyun, simdi)
            oyun['durum'] = 'cevap'
            oyun['sonraki'] = simdi + GOSTERIM
        elif d == 'cevap' and simdi >= oyun['sonraki']:
            if _bitti_mi(oyun):
                _bitir(oyun)
            elif oyun['mod'] == 'kategori':
                if oyun['tur'] and oyun['tur']['kalan'] > 0:
                    oyun['tur']['kalan'] -= 1
                    _yeni_soru(oyun, simdi, oyun['tur']['kategori'])
                else:
                    _kategori_turu(oyun, simdi)
            else:
                _yeni_soru(oyun, simdi)
        else:
            break


def gorunum(oyun, kid, simdi=None):
    """İstemciye gönderilecek görünüm (soru sırasında doğru cevap gizli)."""
    simdi = time.time() if simdi is None else simdi
    oyuncular, takimlar = siralama(oyun)
    v = {
        'id': oyun['id'], 'mod': oyun['mod'], 'mod_ad': MODLAR[oyun['mod']]['ad'], 'durum': oyun['durum'],
        'kurucu_id': oyun['kurucu_id'], 'ayar': oyun['ayar'], 'soru_no': oyun['soru_no'],
        'hedef': _hedef_soru(oyun), 'simdi': simdi, 'sonraki': oyun.get('sonraki'),
        'oyuncular': [{k: p[k] for k in ('id', 'ad', 'avatar', 'takim', 'puan', 'can', 'dogru', 'yanlis', 'seri',
                                          'joker', 'elendi', 'ayrildi')} for p in oyuncular],
        'takimlar': takimlar, 'sonuc': oyun.get('sonuc'), 'mesaj': oyun.get('mesaj'),
        'tur': oyun.get('tur'), 'ben': kid,
    }
    if oyun['durum'] in ('soru', 'cevap') and oyun['soru']:
        s = oyun['soru']
        v['soru'] = {'metin': s['metin'], 'gorsel': s['gorsel'], 'secenekler': s['secenekler'],
                     'kategori': s['kategori'], 'kategori_ad': S.KATEGORILER.get(s['kategori'], ('', ''))[0],
                     'simge': S.KATEGORILER.get(s['kategori'], ('', '❓'))[1], 'bilgi': s['bilgi'], 'kaynak': s['kaynak']}
        v['soru_bas'] = oyun['soru_bas']
        v['soru_bitis'] = _kisisel_bitis(oyun, kid)
        v['sure'] = _sure(oyun)
        v['cevaplayanlar'] = list(oyun['cevaplar'].keys())
        v['ozel'] = oyun['ozel'].get(str(kid), {})
        benim = oyun['cevaplar'].get(str(kid))
        v['benim_secim'] = benim['secim'] if benim else None
        if oyun['durum'] == 'cevap':
            v['soru']['dogru'] = s['dogru']
            v['son'] = oyun['gecmis'][-1] if oyun['gecmis'] else None
            v['secimler'] = {pid: c['secim'] for pid, c in oyun['cevaplar'].items()}
    if oyun['durum'] == 'bitti':
        v['gecmis'] = oyun['gecmis']
    return v
