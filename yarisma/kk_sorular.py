"""E zaten — soru havuzu, cevap karşılaştırma ve tekrarsız soru seçimi."""
import hashlib
import random
import re
import unicodedata
from difflib import SequenceMatcher

from kk_bankasi import SORULAR

KATEGORILER = {
    'futbol': ('Futbol', '⚽'),
    'yasak': ('Garip Yasaklar', '🚫'),
    'hayvan': ('Hayvanlar', '🐙'),
    'tarih': ('Tarih', '🏛️'),
    'bilim': ('Bilim', '🔬'),
    'kelime': ('Kelime ve İsim Kökenleri', '🔤'),
    'cografya': ('Coğrafya', '🌍'),
    'marka': ('Markalar ve Oyunlar', '🏷️'),
    'yemek': ('Yemek', '🍕'),
    'kultur': ('Film, Dizi, Müzik', '🎬'),
    'genel': ('Dünya Garipleri', '🎲'),
    'arkadas': ('Arkadaş Soruları', '🤝'),
}

_TR = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')


def normal(metin):
    """Karşılaştırma için: küçük harf, Türkçe karakter ve aksan yok, noktalama yok."""
    m = str(metin).translate(_TR).lower()
    m = ''.join(c for c in unicodedata.normalize('NFKD', m) if not unicodedata.combining(c))
    m = re.sub(r"[^a-z0-9]+", ' ', m)
    return ' '.join(m.split())


def bilgi_anahtari(metin):
    return hashlib.sha1(normal(metin).encode()).hexdigest()[:16]


def _yap(kategori, metin, cevap, digerleri, kaynak='banka', bilgi=None):
    alt = [x.strip() for x in (digerleri.split('|') if isinstance(digerleri, str) else digerleri) if x.strip()]
    return {'bilgi': bilgi or ('b:' + bilgi_anahtari(metin)), 'kategori': kategori, 'metin': metin,
            'cevap': cevap, 'kabul': alt, 'kaynak': kaynak}


BANKA = [_yap(*s) for s in SORULAR]


def _mesafe(a, b):
    """Levenshtein uzaklığı."""
    onceki = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        simdi = [i]
        for j, y in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (x != y)))
        onceki = simdi
    return onceki[-1]


def cevap_ayni_mi(yazilan, soru):
    """Yazılan yalan aslında doğru cevap mı?
    Yalnızca birebir aynısı, aynı kelimelerin farklı sırası ya da uzun cevaplarda tek harflik yazım hatası sayılır.
    (Almanya/Albanya, Avusturya/Avustralya gibi farklı şeyler yalan olarak kabul edilir.)"""
    y = normal(yazilan)
    if not y:
        return False
    for c in [soru['cevap']] + list(soru.get('kabul') or []):
        n = normal(c)
        if not n:
            continue
        if y == n or sorted(y.split()) == sorted(n.split()):
            return True
        if len(n) >= 8 and abs(len(y) - len(n)) <= 1 and _mesafe(y, n) <= 1:
            return True
    return False


def benzerlik(a, b):
    return SequenceMatcher(None, normal(a), normal(b)).ratio()


def tum_sorular(ek=()):
    gorulen_bilgi = set()
    sonuc = []
    for s in list(BANKA) + list(ek):
        if s['bilgi'] not in gorulen_bilgi:
            gorulen_bilgi.add(s['bilgi'])
            sonuc.append(s)
    return sonuc


def soru_sec(adet, gorulen, kategoriler=None, ek=(), kapali=()):
    """Gruptaki hiç kimsenin görmediği sorulardan, kategorileri dengeli dağıtarak seç."""
    havuz = [s for s in tum_sorular(ek) if s['bilgi'] not in gorulen and s['bilgi'] not in kapali
             and (not kategoriler or s['kategori'] in kategoriler)]
    gruplar = {}
    for s in havuz:
        gruplar.setdefault(s['kategori'], []).append(s)
    for g in gruplar.values():
        random.shuffle(g)
    secilen, son = [], None
    while len(secilen) < adet and any(gruplar.values()):
        adaylar = [k for k, g in gruplar.items() if g and k != son] or [k for k, g in gruplar.items() if g]
        # büyük kategoriler biraz daha sık gelsin ama hiçbiri tekelleşmesin
        k = random.choices(adaylar, weights=[len(gruplar[a]) ** 0.5 for a in adaylar])[0]
        secilen.append(gruplar[k].pop())
        son = k
    return secilen


def kalan_sayisi(gorulen, ek=(), kapali=()):
    sayac = {k: 0 for k in KATEGORILER}
    for s in tum_sorular(ek):
        if s['bilgi'] not in gorulen and s['bilgi'] not in kapali:
            sayac[s['kategori']] = sayac.get(s['kategori'], 0) + 1
    return sayac
