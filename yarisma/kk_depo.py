"""SQLite veri katmanı: kullanıcılar, oyunlar, davetler, görülen sorular, ek sorular, istatistikler."""
import json
import os
import sqlite3
import threading
import time

KLASOR = os.path.dirname(os.path.abspath(__file__))
DB_YOLU = os.environ.get('YARISMA_DB') or os.path.join(KLASOR, 'yarisma.db')
CEVRIMICI_SURESI = 25

_yerel = threading.local()


def baglanti():
    con = getattr(_yerel, 'con', None)
    if con is None or getattr(_yerel, 'yol', None) != DB_YOLU:
        con = sqlite3.connect(DB_YOLU, timeout=20, isolation_level=None, check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA busy_timeout = 20000')
        _yerel.con, _yerel.yol = con, DB_YOLU
    return con


def kur():
    baglanti().executescript("""
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT UNIQUE COLLATE NOCASE NOT NULL, sifre_hash TEXT NOT NULL,
            avatar TEXT DEFAULT '🦊', kayit REAL, son_gorulme REAL DEFAULT 0, yonetici INTEGER DEFAULT 0,
            oyun INTEGER DEFAULT 0, galibiyet INTEGER DEFAULT 0, toplam_puan INTEGER DEFAULT 0,
            dogru INTEGER DEFAULT 0, yanlis INTEGER DEFAULT 0, en_uzun_seri INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS oyunlar (
            id TEXT PRIMARY KEY, durum TEXT NOT NULL, surum INTEGER DEFAULT 0,
            bitti INTEGER DEFAULT 0, guncelleme REAL
        );
        CREATE TABLE IF NOT EXISTS davetler (
            id INTEGER PRIMARY KEY AUTOINCREMENT, oyun_id TEXT, gonderen_id INTEGER,
            alici_id INTEGER, zaman REAL, durum TEXT DEFAULT 'bekliyor'
        );
        CREATE INDEX IF NOT EXISTS davet_alici ON davetler(alici_id, durum);
        CREATE TABLE IF NOT EXISTS gorulen (
            kullanici_id INTEGER, bilgi TEXT, soru_id TEXT, kategori TEXT, metin TEXT,
            dogru_cevap TEXT, verilen TEXT, dogru_mu INTEGER, zaman REAL,
            PRIMARY KEY (kullanici_id, bilgi)
        );
        CREATE TABLE IF NOT EXISTS ek_sorular (
            id TEXT PRIMARY KEY, bilgi TEXT UNIQUE, kategori TEXT, metin TEXT, dogru TEXT,
            yanlislar TEXT, kaynak TEXT, yazar_id INTEGER, zaman REAL, aktif INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS istatistik (
            kullanici_id INTEGER, kategori TEXT, dogru INTEGER DEFAULT 0, toplam INTEGER DEFAULT 0,
            PRIMARY KEY (kullanici_id, kategori)
        );
        CREATE TABLE IF NOT EXISTS bildirimler (
            id INTEGER PRIMARY KEY AUTOINCREMENT, kullanici_id INTEGER, bilgi TEXT, metin TEXT,
            dogru TEXT, neden TEXT, zaman REAL, cozuldu INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS devre_disi (bilgi TEXT PRIMARY KEY, zaman REAL);
        CREATE TABLE IF NOT EXISTS ayarlar (anahtar TEXT PRIMARY KEY, deger TEXT);
    """)


# --- kullanıcılar ---------------------------------------------------------------------------------
def kullanici_ekle(ad, sifre_hash, avatar):
    con = baglanti()
    ilk = con.execute('SELECT COUNT(*) FROM kullanicilar').fetchone()[0] == 0
    cur = con.execute('INSERT INTO kullanicilar (ad, sifre_hash, avatar, kayit, yonetici) VALUES (?,?,?,?,?)',
                      (ad, sifre_hash, avatar, time.time(), 1 if ilk else 0))
    return cur.lastrowid


def kullanici(kid=None, ad=None):
    con = baglanti()
    if kid is not None:
        r = con.execute('SELECT * FROM kullanicilar WHERE id=?', (kid,)).fetchone()
    else:
        r = con.execute('SELECT * FROM kullanicilar WHERE ad=?', (ad,)).fetchone()
    return dict(r) if r else None


def kullanicilar():
    return [dict(r) for r in baglanti().execute('SELECT * FROM kullanicilar ORDER BY ad COLLATE NOCASE')]


def kullanici_guncelle(kid, **alanlar):
    if not alanlar:
        return
    ifade = ', '.join(f'{k}=?' for k in alanlar)
    baglanti().execute(f'UPDATE kullanicilar SET {ifade} WHERE id=?', (*alanlar.values(), kid))


def nabiz(kid):
    baglanti().execute('UPDATE kullanicilar SET son_gorulme=? WHERE id=?', (time.time(), kid))


def cevrimici_mi(k):
    return time.time() - (k.get('son_gorulme') or 0) < CEVRIMICI_SURESI


# --- oyunlar ----------------------------------------------------------------------------------------
def oyun_kaydet_yeni(oyun):
    baglanti().execute('INSERT INTO oyunlar (id, durum, surum, bitti, guncelleme) VALUES (?,?,?,?,?)',
                       (oyun['id'], json.dumps(oyun, ensure_ascii=False), 0, 0, time.time()))


def oyun_oku(oid):
    r = baglanti().execute('SELECT durum FROM oyunlar WHERE id=?', (oid,)).fetchone()
    return json.loads(r['durum']) if r else None


def oyun_degistir(oid, fn):
    """Oyunu kilitleyerek oku, fn(oyun) ile değiştir, kaydet. fn'in dönüş değerini döndürür.
    fn None dışında bir şey döndürse de oyun her durumda kaydedilir."""
    con = baglanti()
    con.execute('BEGIN IMMEDIATE')
    try:
        r = con.execute('SELECT durum FROM oyunlar WHERE id=?', (oid,)).fetchone()
        if not r:
            con.execute('ROLLBACK')
            return None, None
        oyun = json.loads(r['durum'])
        once = r['durum']
        sonuc = fn(oyun)
        yeni = json.dumps(oyun, ensure_ascii=False)
        if yeni != once:
            con.execute('UPDATE oyunlar SET durum=?, surum=surum+1, bitti=?, guncelleme=? WHERE id=?',
                        (yeni, 1 if oyun.get('durum') == 'bitti' else 0, time.time(), oid))
        con.execute('COMMIT')
        return oyun, sonuc
    except Exception:
        con.execute('ROLLBACK')
        raise


def aktif_oyunlar(kid):
    """Kullanıcının içinde olduğu ve bitmemiş oyunlar."""
    sonuc = []
    for r in baglanti().execute('SELECT durum FROM oyunlar WHERE bitti=0 AND guncelleme > ?',
                                (time.time() - 6 * 3600,)):
        o = json.loads(r['durum'])
        if any(p['id'] == kid for p in o['oyuncular']):
            sonuc.append(o)
    return sonuc


def son_oyunlar(kid, adet=20):
    sonuc = []
    for r in baglanti().execute('SELECT durum FROM oyunlar WHERE bitti=1 ORDER BY guncelleme DESC LIMIT 300'):
        o = json.loads(r['durum'])
        if any(p['id'] == kid for p in o['oyuncular']):
            sonuc.append(o)
            if len(sonuc) >= adet:
                break
    return sonuc


def eski_oyunlari_temizle():
    con = baglanti()
    con.execute('DELETE FROM oyunlar WHERE bitti=0 AND guncelleme < ?', (time.time() - 24 * 3600,))
    con.execute("DELETE FROM davetler WHERE zaman < ?", (time.time() - 24 * 3600,))


# --- davetler ---------------------------------------------------------------------------------------
def davet_ekle(oyun_id, gonderen, alici):
    con = baglanti()
    con.execute("DELETE FROM davetler WHERE oyun_id=? AND alici_id=?", (oyun_id, alici))
    con.execute('INSERT INTO davetler (oyun_id, gonderen_id, alici_id, zaman) VALUES (?,?,?,?)',
                (oyun_id, gonderen, alici, time.time()))


def bekleyen_davetler(kid):
    rows = baglanti().execute("""SELECT d.id, d.oyun_id, d.zaman, k.ad AS gonderen, k.avatar
                                 FROM davetler d JOIN kullanicilar k ON k.id=d.gonderen_id
                                 WHERE d.alici_id=? AND d.durum='bekliyor' AND d.zaman > ?
                                 ORDER BY d.zaman DESC""", (kid, time.time() - 3 * 3600))
    return [dict(r) for r in rows]


def davet_kapat(oyun_id, kid, durum):
    baglanti().execute("UPDATE davetler SET durum=? WHERE oyun_id=? AND alici_id=?", (durum, oyun_id, kid))


# --- görülen sorular ------------------------------------------------------------------------------
def gorulen_bilgiler(kullanici_idleri):
    if not kullanici_idleri:
        return set()
    yer = ','.join('?' * len(kullanici_idleri))
    return {r[0] for r in baglanti().execute(f'SELECT DISTINCT bilgi FROM gorulen WHERE kullanici_id IN ({yer})',
                                              list(kullanici_idleri))}


def gorulen_ekle(kayitlar):
    """kayitlar: (kullanici_id, bilgi, soru_id, kategori, metin, dogru_cevap, verilen, dogru_mu)"""
    simdi = time.time()
    baglanti().executemany(
        'INSERT OR IGNORE INTO gorulen VALUES (?,?,?,?,?,?,?,?,?)', [(*k, simdi) for k in kayitlar])


def gorulen_sayisi(kid):
    return baglanti().execute('SELECT COUNT(*) FROM gorulen WHERE kullanici_id=?', (kid,)).fetchone()[0]


def gorulen_gecmis(kid, sayfa=0, adet=50, arama=''):
    sorgu = 'SELECT * FROM gorulen WHERE kullanici_id=?'
    params = [kid]
    if arama:
        sorgu += ' AND metin LIKE ?'
        params.append(f'%{arama}%')
    sorgu += ' ORDER BY zaman DESC LIMIT ? OFFSET ?'
    params += [adet, sayfa * adet]
    return [dict(r) for r in baglanti().execute(sorgu, params)]


# --- ek sorular -------------------------------------------------------------------------------------
def ek_soru_ekle(s, kaynak, yazar_id=None):
    try:
        baglanti().execute('INSERT INTO ek_sorular VALUES (?,?,?,?,?,?,?,?,?,1)',
                           (s['id'], s['bilgi'], s['kategori'], s['metin'], s['dogru'],
                            json.dumps(s['yanlislar'], ensure_ascii=False), kaynak, yazar_id, time.time()))
        return True
    except sqlite3.IntegrityError:
        return False


def ek_sorular(sadece_aktif=True):
    sorgu = 'SELECT * FROM ek_sorular' + (' WHERE aktif=1' if sadece_aktif else '')
    sonuc = []
    for r in baglanti().execute(sorgu):
        d = dict(r)
        d['yanlislar'] = json.loads(d['yanlislar'])
        d['gorsel'] = None
        sonuc.append(d)
    return sonuc


def ek_soru_sayilari():
    return {r[0]: r[1] for r in baglanti().execute(
        'SELECT kaynak, COUNT(*) FROM ek_sorular WHERE aktif=1 GROUP BY kaynak')}


# --- istatistik -----------------------------------------------------------------------------------
def istatistik_ekle(kid, kategori, dogru):
    baglanti().execute("""INSERT INTO istatistik VALUES (?,?,?,1)
                          ON CONFLICT(kullanici_id, kategori) DO UPDATE SET dogru=dogru+?, toplam=toplam+1""",
                       (kid, kategori, 1 if dogru else 0, 1 if dogru else 0))


def istatistikler(kid):
    return {r['kategori']: {'dogru': r['dogru'], 'toplam': r['toplam']}
            for r in baglanti().execute('SELECT * FROM istatistik WHERE kullanici_id=?', (kid,))}


# --- bildirim / devre dışı ------------------------------------------------------------------------
def bildirim_ekle(kid, bilgi, metin, dogru, neden):
    baglanti().execute('INSERT INTO bildirimler (kullanici_id, bilgi, metin, dogru, neden, zaman) VALUES (?,?,?,?,?,?)',
                       (kid, bilgi, metin, dogru, neden, time.time()))


def bildirimler():
    return [dict(r) for r in baglanti().execute(
        """SELECT b.*, k.ad FROM bildirimler b LEFT JOIN kullanicilar k ON k.id=b.kullanici_id
           WHERE cozuldu=0 ORDER BY zaman DESC""")]


def bildirim_coz(bid):
    baglanti().execute('UPDATE bildirimler SET cozuldu=1 WHERE id=?', (bid,))


def devre_disi_birak(bilgi):
    baglanti().execute('INSERT OR IGNORE INTO devre_disi VALUES (?,?)', (bilgi, time.time()))
    baglanti().execute('UPDATE ek_sorular SET aktif=0 WHERE bilgi=?', (bilgi,))


def devre_disi_bilgiler():
    return {r[0] for r in baglanti().execute('SELECT bilgi FROM devre_disi')}


# --- ayarlar ----------------------------------------------------------------------------------------
def ayar(anahtar, varsayilan=None):
    r = baglanti().execute('SELECT deger FROM ayarlar WHERE anahtar=?', (anahtar,)).fetchone()
    return r[0] if r else varsayilan


def ayar_yaz(anahtar, deger):
    baglanti().execute('INSERT OR REPLACE INTO ayarlar VALUES (?,?)', (anahtar, deger))
