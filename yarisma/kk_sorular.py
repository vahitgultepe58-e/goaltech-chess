"""Soru bankası.

Üç kaynaktan soru gelir:
  1. Veri tablolarından otomatik üretilen sorular (başkent, bayrak, plaka, eser-yazar, yıl ...)
  2. Elle yazılmış sorular (veri/*.py içindeki *_SORULARI listeleri)
  3. Veritabanındaki ek sorular (arkadaşların eklediği ve yapay zekânın ürettiği sorular)
Ayrıca bitmeyen "üretken" sorular vardır (zihinden matematik, tarih sıralama ...).

TEKRAR ENGELİ: Her sorunun bir `bilgi` anahtarı vardır. Aynı bilgiyi soran farklı kalıplar
(ör. "Fransa'nın başkenti?" ve "Paris hangi ülkenin başkenti?") aynı anahtarı taşır. Bir oyuncu bir
bilgiyi bir kez gördüyse o bilgiyi soran HİÇBİR soru ona bir daha gelmez.
"""
import hashlib
import random
import re
import unicodedata

from kk_veri import bilim, dil, genel, kultur, spor, tarih, turkiye, ulkeler

KATEGORILER = {
    'cografya': ('Coğrafya', '🌍'),
    'bayrak': ('Bayraklar', '🚩'),
    'tarih': ('Tarih', '🏛️'),
    'bilim': ('Bilim ve Doğa', '🔬'),
    'edebiyat': ('Edebiyat', '📚'),
    'sanat': ('Sanat ve Müzik', '🎨'),
    'sinema': ('Sinema', '🎬'),
    'spor': ('Spor', '⚽'),
    'dil': ('Türkçe', '🔤'),
    'genel': ('Genel Kültür', '💡'),
    'matematik': ('Zihinden Matematik', '🧮'),
    'arkadas': ('Arkadaş Soruları', '✍️'),
}
# Karışık oyunlarda varsayılan olarak seçilen kategoriler (matematik ve arkadaş soruları isteğe bağlı)
VARSAYILAN_KATEGORILER = ['cografya', 'bayrak', 'tarih', 'bilim', 'edebiyat', 'sanat', 'sinema', 'spor', 'dil', 'genel']


def _h(metin):
    return hashlib.sha1(metin.encode('utf-8')).hexdigest()[:16]


def normalle(metin):
    """Karşılaştırma için: küçük harf, aksansız, noktalama yok."""
    metin = metin.replace('İ', 'i').replace('I', 'ı').lower()
    metin = unicodedata.normalize('NFKD', metin)
    metin = ''.join(c for c in metin if not unicodedata.combining(c))
    metin = metin.replace('ı', 'i')
    return re.sub(r'[^a-z0-9 ]+', ' ', metin).split()


def benzerlik(a, b):
    """İki soru metni arasındaki kelime benzerliği (0-1)."""
    x, y = set(normalle(a)), set(normalle(b))
    if not x or not y:
        return 0.0
    return len(x & y) / len(x | y)


def soru(kategori, metin, dogru, yanlislar, bilgi=None, gorsel=None, kaynak='banka'):
    yanlislar = [y for y in dict.fromkeys(yanlislar) if y != dogru][:3]
    if len(yanlislar) < 3:
        return None
    bilgi = bilgi or 'soru:' + _h(' '.join(normalle(metin)))
    return {
        'id': _h(kategori + '|' + metin + '|' + dogru),
        'bilgi': bilgi, 'kategori': kategori, 'metin': metin,
        'dogru': dogru, 'yanlislar': yanlislar, 'gorsel': gorsel, 'kaynak': kaynak,
    }


def _sec(rng, havuz, adet, haric=()):
    """Havuzdan `haric` dışında, birbirinden farklı `adet` öğe seç."""
    aday = [x for x in dict.fromkeys(havuz) if x not in haric]
    rng.shuffle(aday)
    return aday[:adet]


def _rng(*parca):
    return random.Random(_h('|'.join(map(str, parca))))


def _ek(ad, ek_tipi):
    """Türkçe tamlayan eki: Fransa'nın, Peru'nun, Mısır'ın ..."""
    sesli = [c for c in ad.lower() if c in 'aeıioöuü']
    son = sesli[-1] if sesli else 'e'
    unlu_bitis = ad[-1].lower() in 'aeıioöuü'
    if ek_tipi == 'in':
        tablo = {'a': 'ın', 'ı': 'ın', 'e': 'in', 'i': 'in', 'o': 'un', 'u': 'un', 'ö': 'ün', 'ü': 'ün'}
        return ad + "'" + ('n' if unlu_bitis else '') + tablo[son]
    raise ValueError(ek_tipi)


# ---------------------------------------------------------------------------------------------
# Tablolardan üretilen sabit sorular
# ---------------------------------------------------------------------------------------------
UNLU_ULKELER = {'TR', 'DE', 'FR', 'IT', 'ES', 'GB', 'US', 'RU', 'CN', 'JP', 'BR', 'AR', 'EG', 'GR', 'NL',
                'PT', 'CA', 'MX', 'IN', 'AU', 'KR', 'SA', 'IR', 'AZ', 'SE', 'NO', 'CH', 'AT', 'BE', 'PL'}
KITASI_SORULMAZ = {'TR', 'RU', 'KZ', 'EG', 'AZ', 'GE', 'AM', 'CY', 'PA', 'ID', 'TL'}


def _ulke_sorulari():
    out = []
    U = ulkeler.ULKELER
    for ad, baskent, kita, para, iso in U:
        ayni_kita = [u for u in U if u[2] == kita and u[0] != ad]
        diger = [u for u in U if u[0] != ad]
        rng = _rng('ulke', iso)
        if ad not in ulkeler.BASKENT_SORULMAZ:
            yan = _sec(rng, [u[1] for u in ayni_kita] + [u[1] for u in diger][:0], 3, (baskent,))
            if len(yan) < 3:
                yan += _sec(rng, [u[1] for u in diger], 3 - len(yan), set(yan) | {baskent})
            out.append(soru('cografya', f'{_ek(ad, "in")} başkenti neresidir?', baskent, yan, 'baskent:' + iso))
            if ad not in ulkeler.AYNI_ADLI_BASKENT:
                yan = _sec(rng, [u[0] for u in ayni_kita], 3, (ad,))
                out.append(soru('cografya', f'{baskent} hangi ülkenin başkentidir?', ad, yan, 'baskent:' + iso))
        if ad not in ulkeler.BAYRAK_SORULMAZ:
            yan = _sec(rng, [u[0] for u in ayni_kita], 3, (ad,))
            out.append(soru('bayrak', 'Bu bayrak hangi ülkeye aittir?', ad, yan, 'bayrak:' + iso,
                            gorsel=f'https://flagcdn.com/w320/{iso.lower()}.png'))
        if iso not in KITASI_SORULMAZ:
            kitalar = [k for k in ('Avrupa', 'Asya', 'Afrika', 'Kuzey Amerika', 'Güney Amerika', 'Okyanusya') if k != kita]
            out.append(soru('cografya', f'{ad} hangi kıtadadır?', kita, _sec(rng, kitalar, 3), 'kita:' + iso))
        if ad not in ulkeler.PARA_SORULMAZ:
            paralar = [u[3] for u in U]
            yan = _sec(rng, paralar, 3, (para,))
            out.append(soru('cografya', f'{_ek(ad, "in")} para birimi nedir?', para, yan, 'para:' + iso))
            sahip = [u for u in U if u[3] == para]
            if len(sahip) == 1:
                yan = _sec(rng, [u[0] for u in ayni_kita if u[3] != para], 3)
                out.append(soru('cografya', f'"{para}" hangi ülkenin para birimidir?', ad, yan, 'para:' + iso))
    return out


def _turkiye_sorulari():
    out = []
    iller = turkiye.ILLER
    for il, plaka, bolge in iller:
        rng = _rng('il', il)
        yakin = [p for _, p, _ in iller if p != plaka and abs(p - plaka) <= 12]
        yan = [str(p) for p in _sec(rng, yakin, 3)]
        out.append(soru('cografya', f'{_ek(il, "in")} plaka kodu kaçtır?', str(plaka), yan, 'plaka:' + il))
        yan = _sec(rng, [i for i, p, _ in iller if abs(p - plaka) <= 15], 3, (il,))
        out.append(soru('cografya', f'{plaka:02d} plaka kodu hangi ile aittir?', il, yan, 'plaka:' + il))
        bolgeler = [b for b in ('Marmara', 'Ege', 'Akdeniz', 'İç Anadolu', 'Karadeniz', 'Doğu Anadolu', 'Güneydoğu Anadolu') if b != bolge]
        out.append(soru('cografya', f'{il} hangi coğrafi bölgemizdedir?', bolge, _sec(rng, bolgeler, 3), 'bolge:' + il))
    for deniz, iller_ in turkiye.DENIZ_KIYISI.items():
        for il in iller_:
            rng = _rng('kiyi', il)
            yan = _sec(rng, [d for d in turkiye.DENIZ_KIYISI if d != deniz], 3)
            out.append(soru('cografya', f'{il} ilinin kıyısı hangi denizdedir?', deniz, yan, 'kiyi:' + il))
    cb = turkiye.CUMHURBASKANLARI
    for i, ad in enumerate(cb, 1):
        rng = _rng('cb', i)
        out.append(soru('tarih', f'Türkiye Cumhuriyeti\'nin {i}. cumhurbaşkanı kimdir?', ad,
                        _sec(rng, cb, 3, (ad,)), 'cb:' + str(i)))
    for m, d, y in turkiye.COGRAFYA:
        out.append(soru('cografya', m, d, y))
    return out


def _bilim_sorulari():
    out = []
    E = bilim.ELEMENTLER
    for no, ad, sem in E:
        rng = _rng('el', no)
        yan = _sec(rng, [e[2] for e in E], 3, (sem,))
        out.append(soru('bilim', f'{ad} elementinin sembolü nedir?', sem, yan, 'element:' + sem))
        yan = _sec(rng, [e[1] for e in E], 3, (ad,))
        out.append(soru('bilim', f'"{sem}" hangi elementin sembolüdür?', ad, yan, 'element:' + sem))
        if no <= 30 or ad in ('Altın', 'Gümüş', 'Uranyum', 'Kurşun', 'Cıva', 'Platin'):
            yan = [str(n) for n in _sec(rng, [n for n in range(max(1, no - 6), no + 7)], 3, (no,))]
            out.append(soru('bilim', f'{ad} elementinin atom numarası kaçtır?', str(no), yan, 'atomno:' + sem))
    G = bilim.GEZEGENLER
    for i, g in enumerate(G, 1):
        rng = _rng('gez', g)
        out.append(soru('bilim', f'Güneş\'e uzaklık sırasına göre {i}. gezegen hangisidir?', g,
                        _sec(rng, G, 3, (g,)), 'gezegen:' + g))
    for birim, buyukluk in bilim.SI_BIRIMLERI:
        rng = _rng('si', birim)
        yan = _sec(rng, [b for _, b in bilim.SI_BIRIMLERI], 3, (buyukluk,))
        out.append(soru('bilim', f'"{birim}" hangi büyüklüğün birimidir?', buyukluk, yan, 'si:' + birim))
    for kisi, is_ in bilim.BILIM_INSANLARI:
        rng = _rng('bi', kisi)
        yan = _sec(rng, [k for k, _ in bilim.BILIM_INSANLARI], 3, (kisi,))
        out.append(soru('bilim', f'"{is_}" ile tanınan isim kimdir?', kisi, yan, 'bilimci:' + kisi))
    for m, d, y in bilim.BILIM_SORULARI:
        out.append(soru('bilim', m, d, y))
    return out


def _yil_secenekleri(rng, yil):
    fark = 1 if yil > 1900 else (3 if yil > 1500 else 10)
    adaylar = sorted({yil + fark * k for k in range(-6, 7) if k != 0 and yil + fark * k > 0})
    return [str(x) for x in _sec(rng, adaylar, 3)]


def _tarih_sorulari():
    out = []
    for olay, yil in tarih.OLAYLAR:
        rng = _rng('olay', olay)
        out.append(soru('tarih', f'{olay} hangi yılda gerçekleşmiştir?', str(yil), _yil_secenekleri(rng, yil),
                        'yil:' + _h(olay)))
    for m, d, y in tarih.TARIH_SORULARI:
        out.append(soru('tarih', m, d, y))
    return out


def _kultur_sorulari():
    out = []
    yazarlar = sorted({y for _, y in kultur.ESERLER if y != 'Anonim'})
    for eser, yazar in kultur.ESERLER:
        if yazar == 'Anonim':
            continue
        rng = _rng('eser', eser)
        out.append(soru('edebiyat', f'"{eser}" adlı eserin yazarı kimdir?', yazar, _sec(rng, yazarlar, 3, (yazar,)),
                        'eser:' + _h(eser)))
        baska = [e for e, y in kultur.ESERLER if y != yazar]
        out.append(soru('edebiyat', f'Hangisi {_ek(yazar, "in")} eseridir?', eser, _sec(rng, baska, 3),
                        'eser:' + _h(eser)))
    ressamlar = sorted({s for _, s in kultur.TABLOLAR})
    for eser, sanatci in kultur.TABLOLAR:
        rng = _rng('tablo', eser)
        out.append(soru('sanat', f'"{eser}" hangi sanatçının eseridir?', sanatci, _sec(rng, ressamlar, 3, (sanatci,)),
                        'tablo:' + _h(eser)))
    besteciler = [b for b, _ in kultur.BESTECILER]
    for besteci, eser in kultur.BESTECILER:
        rng = _rng('beste', besteci)
        out.append(soru('sanat', f'"{eser}" hangi bestecinin eseridir?', besteci, _sec(rng, besteciler, 3, (besteci,)),
                        'beste:' + _h(besteci)))
    yonetmenler = sorted({y for _, y in kultur.FILMLER})
    for film, yon in kultur.FILMLER:
        rng = _rng('film', film)
        out.append(soru('sinema', f'"{film}" filminin yönetmeni kimdir?', yon, _sec(rng, yonetmenler, 3, (yon,)),
                        'film:' + _h(film)))
    sinema_k = ('film', 'oyuncu', 'yeşilçam', 'festival', 'altın palmiye', 'canlandıran', 'sinema', 'altın ayı')
    edebiyat_k = ('şair', 'dize', 'roman', 'edebiyat', 'yazar', 'mesnevi', 'divan', 'tiyatro', 'oyununun', 'meddah')
    for m, d, y in kultur.KULTUR_SORULARI:
        k = m.lower()
        kat = 'sinema' if any(x in k for x in sinema_k) else 'edebiyat' if any(x in k for x in edebiyat_k) else 'sanat'
        out.append(soru(kat, m, d, y))
    return out


def _spor_sorulari():
    out = []
    ulkeler_ = sorted({s for _, _, s in spor.DUNYA_KUPASI} | {'Hollanda', 'Hırvatistan', 'Macaristan', 'Çekoslovakya', 'İsveç'})
    for yil, ev, sampiyon in spor.DUNYA_KUPASI:
        rng = _rng('dk', yil)
        out.append(soru('spor', f'{yil} FIFA Dünya Kupası\'nı hangi ülke kazanmıştır?', sampiyon,
                        _sec(rng, ulkeler_, 3, (sampiyon,)), 'dk-sampiyon:' + str(yil)))
        evler = sorted({e for _, e, _ in spor.DUNYA_KUPASI})
        out.append(soru('spor', f'{yil} FIFA Dünya Kupası hangi ülkede düzenlenmiştir?', ev,
                        _sec(rng, evler, 3, (ev,)), 'dk-ev:' + str(yil)))
    sehirler = sorted({s for _, s in spor.OLIMPIYATLAR})
    for yil, sehir in spor.OLIMPIYATLAR:
        rng = _rng('olimp', yil)
        out.append(soru('spor', f'{yil} Yaz Olimpiyat Oyunları hangi şehirde düzenlenmiştir?', sehir,
                        _sec(rng, sehirler, 3, (sehir,)), 'olimp:' + str(yil)))
    for m, d, y in spor.SPOR_SORULARI:
        out.append(soru('spor', m, d, y))
    return out


def _dil_sorulari():
    out = []
    cevaplar = [re.search(r'\[(.+?)\]', a).group(1) for a in dil.ATASOZLERI]
    for a, c in zip(dil.ATASOZLERI, cevaplar):
        rng = _rng('ata', a)
        metin = 'Atasözünü tamamlayın: "' + re.sub(r'\[.+?\]', '_____', a) + '"'
        out.append(soru('dil', metin, c, _sec(rng, cevaplar, 3, (c,)), 'atasozu:' + _h(a)))
    anlamlar = [an for _, an in dil.DEYIMLER]
    for deyim, anlam in dil.DEYIMLER:
        rng = _rng('deyim', deyim)
        yan = _sec(rng, [x for x in anlamlar if benzerlik(x, anlam) < 0.4], 3, (anlam,))
        out.append(soru('dil', f'"{deyim}" deyiminin anlamı nedir?', anlam, yan, 'deyim:' + _h(deyim)))
        if anlamlar.count(anlam) == 1:
            yan = _sec(rng, [d for d, an in dil.DEYIMLER if benzerlik(an, anlam) < 0.4], 3)
            out.append(soru('dil', f'"{anlam}" anlamına gelen deyim hangisidir?', deyim, yan, 'deyim:' + _h(deyim)))
    es = [e for _, e in dil.ES_ANLAMLI]
    for k, e in dil.ES_ANLAMLI:
        rng = _rng('es', k)
        out.append(soru('dil', f'"{k}" kelimesinin eş anlamlısı hangisidir?', e, _sec(rng, es, 3, (e,)), 'es:' + k))
    zit = [z for _, z in dil.ZIT_ANLAMLI]
    for k, z in dil.ZIT_ANLAMLI:
        rng = _rng('zit', k)
        out.append(soru('dil', f'"{k}" kelimesinin zıt anlamlısı hangisidir?', z, _sec(rng, zit, 3, (z,)), 'zit:' + k))
    for dogru, yanlis in dil.YAZIM:
        out.append(soru('dil', 'Hangisinin yazımı doğrudur?', dogru, yanlis, 'yazim:' + dogru))
    return out


def _genel_sorulari():
    out = []
    for m, d, y in genel.GENEL_SORULAR:
        out.append(soru('genel', m, d, y))
    return out


def _bankayi_kur():
    tum = (_ulke_sorulari() + _turkiye_sorulari() + _bilim_sorulari() + _tarih_sorulari() +
           _kultur_sorulari() + _spor_sorulari() + _dil_sorulari() + _genel_sorulari())
    tum = [s for s in tum if s]
    goruldu, sonuc = set(), []
    for s in tum:                      # aynı id iki kez olmasın
        if s['id'] not in goruldu:
            goruldu.add(s['id'])
            sonuc.append(s)
    return sonuc


BANKA = _bankayi_kur()
KATEGORI_HAVUZU = {}
for _s in BANKA:
    KATEGORI_HAVUZU.setdefault(_s['kategori'], []).append(_s)


# ---------------------------------------------------------------------------------------------
# Üretken (bitmeyen) sorular: her çağrıda farklı soru üretebilir; bilgi anahtarı sorunun kendisidir.
# ---------------------------------------------------------------------------------------------
def _sayi(n):
    return f'{n:,}'.replace(',', '.')


def _matematik(rng):
    tur = rng.randrange(9)
    if tur == 0:
        a, b = rng.randint(12, 99), rng.randint(12, 99)
        m, c = f'{a} × {b} kaçtır?', a * b
    elif tur == 1:
        a, b, c_ = rng.randint(100, 999), rng.randint(100, 999), rng.randint(10, 99)
        m, c = f'{a} + {b} − {c_} kaçtır?', a + b - c_
    elif tur == 2:
        yuzde = rng.choice([5, 10, 15, 20, 25, 30, 40, 50, 75])
        sayi = rng.choice(range(20, 2001, 20))
        if sayi * yuzde % 100:
            sayi = sayi * 4
        m, c = f'{_sayi(sayi)} sayısının %{yuzde}\'i kaçtır?', sayi * yuzde // 100
    elif tur == 3:
        a = rng.randint(11, 40)
        m, c = f'{a}² (karesi) kaçtır?', a * a
    elif tur == 4:
        b = rng.randint(6, 19)
        c = rng.randint(12, 60)
        m = f'{_sayi(b * c)} ÷ {b} kaçtır?'
    elif tur == 5:
        bas, fark, carpan = rng.randint(1, 20), rng.randint(2, 9), rng.choice([2, 3])
        if rng.random() < 0.5:
            dizi = [bas + fark * i for i in range(5)]
            c = bas + fark * 5
        else:
            dizi = [bas * carpan ** i for i in range(5)]
            c = bas * carpan ** 5
        m = 'Dizide sıradaki sayı hangisidir? ' + ', '.join(map(str, dizi)) + ', ?'
    elif tur == 6:
        yil = rng.randint(1000, 2100)
        c = _roma(yil)
        yan = list(dict.fromkeys(_roma(yil + d) for d in rng.sample([-11, -10, -9, -5, -1, 1, 5, 9, 10, 40, 50], 5)))
        yan = [y for y in yan if y != c][:3]
        return soru('matematik', f'{yil} sayısı Roma rakamıyla nasıl yazılır?', c, yan, 'mat:roma:' + str(yil), kaynak='uretken')
    elif tur == 7:
        a = rng.randint(2, 12)
        b = rng.randint(2, 5)
        m, c = f'{a} üzeri {b} ({a}^{b}) kaçtır?', a ** b
    else:
        birim = rng.choice([('kilometre', 'metre', 1000), ('saat', 'dakika', 60), ('kilogram', 'gram', 1000), ('dakika', 'saniye', 60)])
        n = rng.randint(2, 40) * rng.choice([1, 5])
        m, c = f'{n} {birim[0]} kaç {birim[1]} eder?', n * birim[2]
    yan = set()
    while len(yan) < 3:
        d = rng.choice([-1, 1]) * rng.choice([1, 2, 3, 5, 10, 11, 9, 20, 100, max(1, abs(c) // 10)])
        if c + d != c and c + d >= 0:
            yan.add(c + d)
    return soru('matematik', m, _sayi(c), [_sayi(x) for x in yan], 'mat:' + _h(m), kaynak='uretken')


def _roma(n):
    tablo = [(1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'),
             (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
    s = ''
    for d, h in tablo:
        while n >= d:
            s += h
            n -= d
    return s


def _tarih_sirala(rng):
    """4 olaydan en önce / en son gerçekleşeni sor (binlerce kombinasyon)."""
    olaylar = tarih.OLAYLAR
    for _ in range(50):
        sec = rng.sample(olaylar, 4)
        yillar = sorted(y for _, y in sec)
        if all(b - a >= 4 for a, b in zip(yillar, yillar[1:])):
            break
    else:
        return None
    en_once = rng.random() < 0.5
    hedef = min(sec, key=lambda x: x[1]) if en_once else max(sec, key=lambda x: x[1])
    metin = 'Hangisi diğerlerinden ' + ('DAHA ÖNCE' if en_once else 'DAHA SONRA') + ' gerçekleşmiştir?'
    anahtar = 'sira:' + ('o' if en_once else 's') + ':' + _h('|'.join(sorted(o for o, _ in sec)))
    return soru('tarih', metin, hedef[0], [o for o, _ in sec if o != hedef[0]], anahtar, kaynak='uretken')


def _baskent_disinda(rng):
    """Hangisi X kıtasında DEĞİLDİR? (çok sayıda kombinasyon)"""
    U = [u for u in ulkeler.ULKELER if u[4] not in KITASI_SORULMAZ]
    kita = rng.choice(['Avrupa', 'Asya', 'Afrika', 'Güney Amerika'])
    icinde = [u[0] for u in U if u[2] == kita]
    disinda = [u[0] for u in U if u[2] != kita]
    uc = rng.sample(icinde, 3)
    tek = rng.choice(disinda)
    anahtar = 'kitadisi:' + _h(kita + '|' + '|'.join(sorted(uc + [tek])))
    return soru('cografya', f'Hangisi {kita} kıtasında DEĞİLDİR?', tek, uc, anahtar, kaynak='uretken')


def _nufus_karsilastir(rng):
    """Plaka kodu en büyük/küçük olanı bul."""
    iller = rng.sample(turkiye.ILLER, 4)
    buyuk = rng.random() < 0.5
    hedef = max(iller, key=lambda x: x[1]) if buyuk else min(iller, key=lambda x: x[1])
    metin = 'Hangisinin plaka kodu en ' + ('BÜYÜKTÜR?' if buyuk else 'KÜÇÜKTÜR?')
    anahtar = 'plakakiyas:' + ('b' if buyuk else 'k') + ':' + _h('|'.join(sorted(i[0] for i in iller)))
    return soru('cografya', metin, hedef[0], [i[0] for i in iller if i != hedef], anahtar, kaynak='uretken')


def _element_kiyas(rng):
    E = bilim.ELEMENTLER
    sec = rng.sample(E, 4)
    buyuk = rng.random() < 0.5
    hedef = max(sec) if buyuk else min(sec)
    metin = 'Hangisinin atom numarası en ' + ('BÜYÜKTÜR?' if buyuk else 'KÜÇÜKTÜR?')
    anahtar = 'elkiyas:' + ('b' if buyuk else 'k') + ':' + _h('|'.join(sorted(e[2] for e in sec)))
    return soru('bilim', metin, hedef[1], [e[1] for e in sec if e != hedef], anahtar, kaynak='uretken')


URETKENLER = {
    'matematik': [_matematik],
    'tarih': [_tarih_sirala],
    'cografya': [_baskent_disinda, _nufus_karsilastir],
    'bilim': [_element_kiyas],
}


# ---------------------------------------------------------------------------------------------
# Soru seçimi
# ---------------------------------------------------------------------------------------------
def soru_sec(kategori, gorulen, ek_havuz=(), rng=None, kullanilan=(), devre_disi=()):
    """`gorulen` bilgi anahtarları dışında, kategoriden rastgele bir soru döndür (yoksa None).

    Önce sabit bankadan ve ek sorulardan (arkadaş / yapay zekâ) seçer; ancak bunlar bittiyse veya
    küçük bir olasılıkla üretken sorulara başvurur, böylece oyun hiçbir zaman tekrara düşmez."""
    rng = rng or random.Random()
    yasak = set(gorulen) | set(kullanilan) | set(devre_disi)
    adaylar = [s for s in KATEGORI_HAVUZU.get(kategori, []) if s['bilgi'] not in yasak]
    adaylar += [s for s in ek_havuz if s['kategori'] == kategori and s['bilgi'] not in yasak]
    uretkenler = URETKENLER.get(kategori, [])
    if adaylar and (not uretkenler or rng.random() > 0.12):
        return rng.choice(adaylar)
    for _ in range(80):
        if not uretkenler:
            break
        s = rng.choice(uretkenler)(rng)
        if s and s['bilgi'] not in yasak:
            return s
    return rng.choice(adaylar) if adaylar else None


def kalan_sayisi(kategori, gorulen, ek_havuz=(), devre_disi=()):
    yasak = set(gorulen) | set(devre_disi)
    bilgiler = {s['bilgi'] for s in KATEGORI_HAVUZU.get(kategori, [])}
    bilgiler |= {s['bilgi'] for s in ek_havuz if s['kategori'] == kategori}
    return len(bilgiler - yasak)


def toplam_bilgi_sayisi():
    return len({s['bilgi'] for s in BANKA})
