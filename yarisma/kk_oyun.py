"""E zaten — blöf oyunu motoru.

Akış: lobi -> (her tur) yalan -> secim -> sonuc -> ... -> bitti
Zamana bağlı geçişler her istekte ilerlet() ile yapılır (sunucuda arka plan işi yok).
"""
import random
import secrets
import string
import threading
import time

import kk_depo as depo
import kk_sorular as S

TUR_SAYILARI = (3, 5, 7, 10, 15)
YALAN_SURELERI = (30, 45, 60, 90)
SECIM_SURELERI = (20, 30, 45)
DOGRU_PUANI = 1000
KANDIRMA_PUANI = 500
SONUC_SURESI_SABIT = 6        # sonuç ekranı: bu kadar + seçenek başına 3 sn (herkes "devam" derse erken geçer)
EN_COK_OYUNCU = 8

_ek_onbellek = {'zaman': 0, 'liste': []}
_ek_kilit = threading.Lock()


def ek_havuz():
    """Arkadaşların eklediği sorular (30 sn önbellekli)."""
    with _ek_kilit:
        if time.time() - _ek_onbellek['zaman'] > 30:
            _ek_onbellek['liste'] = [
                {'bilgi': r['bilgi'], 'kategori': r['kategori'], 'metin': r['metin'], 'cevap': r['dogru'],
                 'kabul': r['yanlislar'] or [], 'kaynak': r['kaynak'], 'yazar_id': r.get('yazar_id')}
                for r in depo.ek_sorular()]
            _ek_onbellek['zaman'] = time.time()
        return _ek_onbellek['liste']


def ek_havuzu_yenile():
    with _ek_kilit:
        _ek_onbellek['zaman'] = 0


def _kod():
    return ''.join(secrets.choice('ABCDEFGHJKLMNPRSTUVYZ23456789') for _ in range(5))


def _oyuncu_kaydi(k):
    return {'id': k['id'], 'ad': k['ad'], 'avatar': k['avatar'], 'puan': 0, 'ayrildi': False,
            'bulma': 0, 'kandirma': 0, 'kanma': 0}


def yeni_oyun(kurucu, ayar=None):
    o = {'id': _kod(), 'kurucu_id': kurucu['id'], 'durum': 'lobi', 'olusturma': time.time(), 'baslangic': None,
         'ayar': {'tur': 7, 'yalan_sure': 45, 'secim_sure': 30, 'kategoriler': []},
         'oyuncular': [_oyuncu_kaydi(kurucu)], 'sorular': [], 'tur_no': -1, 'bitis': 0,
         'yalanlar': {}, 'secimler': {}, 'devam': [], 'secenekler': [], 'tur_sonucu': None,
         'gecmis': [], 'sonuc': None, 'durtmeler': []}
    ayar_guncelle(o, ayar or {})
    return o


def ayar_guncelle(o, ayar):
    a = o['ayar']
    if ayar.get('tur') in TUR_SAYILARI:
        a['tur'] = ayar['tur']
    if ayar.get('yalan_sure') in YALAN_SURELERI:
        a['yalan_sure'] = ayar['yalan_sure']
    if ayar.get('secim_sure') in SECIM_SURELERI:
        a['secim_sure'] = ayar['secim_sure']
    if isinstance(ayar.get('kategoriler'), list):
        a['kategoriler'] = [k for k in ayar['kategoriler'] if k in S.KATEGORILER]


def _oyuncu(o, kid):
    return next((p for p in o['oyuncular'] if p['id'] == kid), None)


def _aktifler(o):
    return [p for p in o['oyuncular'] if not p['ayrildi']]


def katil(o, k):
    p = _oyuncu(o, k['id'])
    if p:
        if p['ayrildi'] and o['durum'] != 'bitti':
            p['ayrildi'] = False
        return None
    if o['durum'] != 'lobi':
        return 'Oyun başlamış, artık katılamazsın.'
    if len(o['oyuncular']) >= EN_COK_OYUNCU:
        return 'Oda dolu.'
    o['oyuncular'].append(_oyuncu_kaydi(k))
    return None


def ayril(o, kid, simdi=None):
    p = _oyuncu(o, kid)
    if not p:
        return
    if o['durum'] == 'lobi':
        o['oyuncular'].remove(p)
        if o['kurucu_id'] == kid and o['oyuncular']:
            o['kurucu_id'] = o['oyuncular'][0]['id']
        if not o['oyuncular']:
            o['durum'], o['sonuc'] = 'bitti', {'iptal': True, 'kazananlar': []}
        return
    p['ayrildi'] = True
    if o['durum'] != 'bitti' and len(_aktifler(o)) < 2:
        _bitir(o)
    else:
        _ilerlet(o, time.time() if simdi is None else simdi)


def baslat(o, simdi=None):
    simdi = time.time() if simdi is None else simdi
    if o['durum'] != 'lobi':
        return 'Oyun zaten başladı.'
    if len(o['oyuncular']) < 2:
        return 'En az 2 oyuncu gerekli (en eğlencelisi 3-4 kişi).'
    gorulen = depo.gorulen_bilgiler([p['id'] for p in o['oyuncular']])
    sorular = S.soru_sec(o['ayar']['tur'], gorulen, o['ayar']['kategoriler'] or None, ek_havuz(),
                         depo.devre_disi_bilgiler())
    if len(sorular) < o['ayar']['tur']:
        return (f'Bu kategorilerde grubun görmediği yalnızca {len(sorular)} soru kaldı. '
                'Tur sayısını azaltın, kategori ekleyin ya da "Soru Ekle"den yeni soru yazın.')
    o['sorular'] = sorular
    o['baslangic'] = simdi
    _yeni_tur(o, simdi)
    return None


def _carpan(o, tur_no=None):
    tur_no = o['tur_no'] if tur_no is None else tur_no
    return 2 if tur_no == len(o['sorular']) - 1 else 1


def _yeni_tur(o, simdi):
    o['tur_no'] += 1
    if o['tur_no'] >= len(o['sorular']):
        _bitir(o)
        return
    o['durum'] = 'yalan'
    o['bitis'] = simdi + o['ayar']['yalan_sure']
    o['yalanlar'], o['secimler'], o['devam'], o['secenekler'], o['tur_sonucu'] = {}, {}, [], [], None
    s = o['sorular'][o['tur_no']]
    # Soru ekrana geldiği an herkes için "görüldü": bir daha hiçbirinize gelmez
    depo.gorulen_ekle([(p['id'], s['bilgi'], s['bilgi'], s['kategori'], s['metin'], s['cevap'], '', 0)
                       for p in o['oyuncular']])


def yalan_yaz(o, kid, metin, simdi=None):
    simdi = time.time() if simdi is None else simdi
    if o['durum'] != 'yalan':
        return 'Şu an yalan yazma zamanı değil.'
    p = _oyuncu(o, kid)
    if not p or p['ayrildi']:
        return 'Bu oyunda değilsin.'
    metin = ' '.join(str(metin or '').split())[:60]
    if not S.normal(metin):
        return 'Bir şey yaz!'
    s = o['sorular'][o['tur_no']]
    if S.cevap_ayni_mi(metin, s):
        return 'Bu doğru cevap, yalan yaz!'
    o['yalanlar'][str(kid)] = metin
    _ilerlet(o, simdi)
    return None


def _secim_baslat(o, simdi):
    s = o['sorular'][o['tur_no']]
    birlesik = {}
    for kid, metin in o['yalanlar'].items():
        n = S.normal(metin)
        if n not in birlesik:
            birlesik[n] = {'metin': metin, 'sahipler': [], 'dogru': False}
        birlesik[n]['sahipler'].append(int(kid))
    secenekler = list(birlesik.values()) + [{'metin': s['cevap'], 'sahipler': [], 'dogru': True}]
    random.shuffle(secenekler)
    for i, x in enumerate(secenekler):
        x['id'] = i
    o['secenekler'] = secenekler
    o['durum'] = 'secim'
    o['bitis'] = simdi + o['ayar']['secim_sure']
    # Doğru cevaptan başka seçeneği olmayan (herkesin kendi yalanı tek) oyuncu yoksa seçime gerek kalmaz
    if not any(_secebilecek(o, p['id']) for p in _aktifler(o)):
        _puanla(o, simdi)


def _secebilecek(o, kid):
    return any(kid not in x['sahipler'] for x in o['secenekler'])


def sec(o, kid, secenek_id, simdi=None):
    simdi = time.time() if simdi is None else simdi
    if o['durum'] != 'secim':
        return 'Şu an seçim zamanı değil.'
    p = _oyuncu(o, kid)
    if not p or p['ayrildi']:
        return 'Bu oyunda değilsin.'
    x = next((x for x in o['secenekler'] if x['id'] == secenek_id), None)
    if not x:
        return 'Geçersiz seçim.'
    if kid in x['sahipler']:
        return 'Kendi yalanını seçemezsin!'
    o['secimler'][str(kid)] = secenek_id
    _ilerlet(o, simdi)
    return None


def _puanla(o, simdi):
    c = _carpan(o)
    kazanc = {p['id']: 0 for p in o['oyuncular']}
    for kid_s, sid in o['secimler'].items():
        kid = int(kid_s)
        x = next(x for x in o['secenekler'] if x['id'] == sid)
        x.setdefault('secenler', []).append(kid)
        secen = _oyuncu(o, kid)
        if x['dogru']:
            kazanc[kid] += DOGRU_PUANI * c
            secen['bulma'] += 1
        else:
            secen['kanma'] += 1
            for sahip in x['sahipler']:
                kazanc[sahip] += KANDIRMA_PUANI * c
                _oyuncu(o, sahip)['kandirma'] += 1
    for x in o['secenekler']:
        x.setdefault('secenler', [])
    for p in o['oyuncular']:
        p['puan'] += kazanc[p['id']]
    s = o['sorular'][o['tur_no']]
    o['tur_sonucu'] = {'kazanc': {str(k): v for k, v in kazanc.items()}, 'carpan': c}
    o['gecmis'].append({'metin': s['metin'], 'cevap': s['cevap'], 'kategori': s['kategori'],
                        'yalanlar': [{'metin': x['metin'], 'sahipler': x['sahipler'], 'secenler': x['secenler']}
                                     for x in o['secenekler'] if not x['dogru']]})
    o['durum'] = 'sonuc'
    o['bitis'] = simdi + SONUC_SURESI_SABIT + 3 * len(o['secenekler'])


def devam(o, kid, simdi=None):
    simdi = time.time() if simdi is None else simdi
    if o['durum'] == 'sonuc' and kid not in o['devam']:
        o['devam'].append(kid)
        _ilerlet(o, simdi)


def _bekleyenler(o):
    """Bu aşamada henüz işini yapmamış (yalan yazmamış / seçmemiş / devam dememiş) aktif oyuncular."""
    d = o['durum']
    aktif = _aktifler(o)
    if d == 'yalan':
        return [p['id'] for p in aktif if str(p['id']) not in o['yalanlar']]
    if d == 'secim':
        return [p['id'] for p in aktif if str(p['id']) not in o['secimler'] and _secebilecek(o, p['id'])]
    if d == 'sonuc':
        return [p['id'] for p in aktif if p['id'] not in o['devam']]
    return []


def durt(o, kid, hedef, simdi=None):
    """İşini bitiren oyuncu, bekleyen arkadaşını dürter (aynı kişiye 8 sn'de bir)."""
    simdi = time.time() if simdi is None else simdi
    bekleyen = _bekleyenler(o)
    if kid in bekleyen:
        return 'Önce kendi hamleni yap!'
    if hedef not in bekleyen or hedef == kid:
        return 'O zaten hazır.'
    liste = o.setdefault('durtmeler', [])
    if any(d['kimden'] == kid and d['kime'] == hedef and simdi - d['zaman'] < 8 for d in liste):
        return 'Biraz bekle, az önce dürttün.'
    liste.append({'kimden': kid, 'kime': hedef, 'zaman': simdi})
    del liste[:-40]
    return None


def siralama(o):
    return sorted(o['oyuncular'], key=lambda p: (-p['puan'], -p['kandirma'], p['ad']))


def _bitir(o):
    o['durum'] = 'bitti'
    o['bitis'] = 0
    sira = siralama(o)
    kazananlar = [p['id'] for p in sira if p['puan'] == sira[0]['puan'] and p['puan'] > 0] if sira else []
    o['sonuc'] = {'kazananlar': kazananlar}
    for p in o['oyuncular']:
        k = depo.kullanici(p['id'])
        if k:
            depo.kullanici_guncelle(
                p['id'], oyun=k['oyun'] + 1, galibiyet=k['galibiyet'] + (p['id'] in kazananlar),
                toplam_puan=k['toplam_puan'] + p['puan'], dogru=k['dogru'] + p['bulma'],
                yanlis=k['yanlis'] + p['kanma'], en_uzun_seri=k['en_uzun_seri'] + p['kandirma'])


def _ilerlet(o, simdi):
    for _ in range(50):
        d = o['durum']
        aktif = _aktifler(o)
        if d in ('lobi', 'bitti'):
            return
        if len(aktif) < 2:
            _bitir(o)
            return
        if d == 'yalan':
            if simdi >= o['bitis'] or all(str(p['id']) in o['yalanlar'] for p in aktif):
                _secim_baslat(o, simdi)
                continue
        elif d == 'secim':
            if simdi >= o['bitis'] or all(str(p['id']) in o['secimler'] for p in aktif
                                          if _secebilecek(o, p['id'])):
                _puanla(o, simdi)
                continue
        elif d == 'sonuc':
            if simdi >= o['bitis'] or all(p['id'] in o['devam'] for p in aktif):
                _yeni_tur(o, simdi)
                continue
        return


def ilerlet(o, simdi=None):
    _ilerlet(o, time.time() if simdi is None else simdi)


def gorunum(o, kid, simdi=None):
    """Oyuncuya gösterilecek durum: sonuç gelene kadar kimin ne yazdığı ve doğru cevap gizli."""
    simdi = time.time() if simdi is None else simdi
    d = o['durum']
    g = {'id': o['id'], 'durum': d, 'kurucu_id': o['kurucu_id'], 'ayar': o['ayar'], 'simdi': simdi,
         'bitis': o['bitis'], 'tur_no': o['tur_no'], 'tur_sayisi': len(o['sorular']) or o['ayar']['tur'],
         'ben': kid,
         'oyuncular': [{k: p[k] for k in ('id', 'ad', 'avatar', 'puan', 'ayrildi', 'bulma', 'kandirma', 'kanma')}
                       for p in o['oyuncular']],
         'sonuc': o['sonuc'], 'bekleyenler': _bekleyenler(o),
         'durtmeler': [{'kimden': d['kimden'], 'zaman': d['zaman']} for d in o.get('durtmeler', [])
                       if d['kime'] == kid and simdi - d['zaman'] < 15]}
    if d in ('yalan', 'secim', 'sonuc'):
        s = o['sorular'][o['tur_no']]
        g['soru'] = {'metin': s['metin'], 'kategori': s['kategori'],
                     'kategori_ad': S.KATEGORILER.get(s['kategori'], ('', ''))[0],
                     'simge': S.KATEGORILER.get(s['kategori'], ('', '❓'))[1], 'carpan': _carpan(o)}
    if d == 'yalan':
        g['yazanlar'] = [int(x) for x in o['yalanlar']]
        g['benim_yalanim'] = o['yalanlar'].get(str(kid))
    elif d == 'secim':
        g['secenekler'] = [{'id': x['id'], 'metin': x['metin'], 'benim': kid in x['sahipler']}
                           for x in o['secenekler']]
        g['secenler'] = [int(x) for x in o['secimler']]
        g['benim_secimim'] = o['secimler'].get(str(kid))
    elif d == 'sonuc':
        s = o['sorular'][o['tur_no']]
        # Yalanlar önce (en çok kandıran en sonda), doğru cevap en son açılır
        yalanlar = sorted([x for x in o['secenekler'] if not x['dogru']], key=lambda x: len(x['secenler']))
        g['aciklama'] = [{'metin': x['metin'], 'dogru': x['dogru'], 'sahipler': x['sahipler'],
                          'secenler': x['secenler']}
                         for x in yalanlar + [x for x in o['secenekler'] if x['dogru']]]
        g['cevap'] = s['cevap']
        g['tur_sonucu'] = o['tur_sonucu']
        g['devam'] = o['devam']
    elif d == 'bitti':
        g['gecmis'] = o['gecmis']
    return g
