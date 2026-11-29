"""SQLite veri katmanı: odalar, bağlantılar, eşleşme kuyruğu, kullanıcılar, maçlar.

Odalar JSON olarak saklanır; her değişiklik `BEGIN IMMEDIATE` ile kilitlenmiş bir işlem içinde yapılır,
böylece sunucu birden fazla işlemle (worker) çalışsa da iki istek aynı odayı aynı anda bozamaz.
"""
import json
import os
import sqlite3
import threading
import time

DB_YOLU = os.environ.get('GOALTECH_DB') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'goaltech_chess.db')
ODA_OMRU = 24 * 60 * 60          # 24 saat dokunulmayan oda silinir
BAGLANTI_SURESI = 30             # bu kadar saniye ses gelmezse oyuncu "bağlı değil"
KUYRUK_SURESI = 15               # kuyruktaki oyuncu bu kadar saniye sormazsa düşer
OLAY_OMRU = 90 * 24 * 60 * 60    # yönetim paneli kayıtları 90 gün saklanır

_yerel = threading.local()
_onbellek = {}                   # oda_id -> (surum, durum)  (sadece okuma için)
_onbellek_kilit = threading.Lock()
degisim_kancalari = []           # fn(oda_id, surum): oda değişince çağrılır (WebSocket bildirimi için)


def baglanti():
    con = getattr(_yerel, 'con', None)
    if con is None:
        con = sqlite3.connect(DB_YOLU, timeout=20, isolation_level=None, check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA busy_timeout = 20000')
        if os.environ.get('GOALTECH_WAL') == '1':
            # WAL hızlıdır ama ağ dosya sistemlerinde (ör. PythonAnywhere) güvenilir değildir; sadece istenirse açılır
            try:
                con.execute('PRAGMA journal_mode = WAL')
            except sqlite3.OperationalError:
                pass
        _yerel.con = con
    return con


def kur():
    con = baglanti()
    con.executescript("""
        CREATE TABLE IF NOT EXISTS odalar (
            id TEXT PRIMARY KEY, surum INTEGER NOT NULL, durum TEXT NOT NULL,
            tur TEXT, bitti INTEGER DEFAULT 0, beyaz_ad TEXT, siyah_ad TEXT,
            beyaz_elo INTEGER, siyah_elo INTEGER, sure_ayari TEXT, hamle_sayisi INTEGER DEFAULT 0,
            guncelleme REAL
        );
        CREATE INDEX IF NOT EXISTS odalar_guncelleme ON odalar(guncelleme);
        CREATE TABLE IF NOT EXISTS baglantilar (
            oda TEXT, taraf TEXT, son REAL, PRIMARY KEY (oda, taraf)
        );
        CREATE TABLE IF NOT EXISTS kuyruk (
            kimlik TEXT PRIMARY KEY, ad TEXT, kullanici_id INTEGER, elo INTEGER,
            sure_ayari TEXT, zaman REAL, son REAL, oda TEXT, taraf TEXT
        );
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT UNIQUE COLLATE NOCASE NOT NULL, sifre_hash TEXT NOT NULL,
            elo INTEGER DEFAULT 1200, oyun INTEGER DEFAULT 0, galibiyet INTEGER DEFAULT 0,
            maglubiyet INTEGER DEFAULT 0, beraberlik INTEGER DEFAULT 0, olusturma REAL
        );
        CREATE TABLE IF NOT EXISTS maclar (
            id INTEGER PRIMARY KEY AUTOINCREMENT, oda TEXT,
            beyaz_id INTEGER, siyah_id INTEGER, beyaz_ad TEXT, siyah_ad TEXT,
            sonuc TEXT, sebep TEXT, uci TEXT, san TEXT, sure_ayari TEXT, tur TEXT, bot_zorluk TEXT,
            puanli INTEGER DEFAULT 0, beyaz_elo INTEGER, siyah_elo INTEGER,
            beyaz_degisim INTEGER, siyah_degisim INTEGER, tarih REAL
        );
        CREATE TABLE IF NOT EXISTS olaylar (
            id INTEGER PRIMARY KEY AUTOINCREMENT, zaman REAL NOT NULL, tur TEXT NOT NULL,
            kullanici_id INTEGER, ad TEXT, ziyaretci TEXT, cihaz TEXT, detay TEXT
        );
        CREATE INDEX IF NOT EXISTS olaylar_zaman ON olaylar(zaman);
        CREATE INDEX IF NOT EXISTS maclar_beyaz ON maclar(beyaz_id);
        CREATE INDEX IF NOT EXISTS maclar_siyah ON maclar(siyah_id);
    """)
    # Eski veritabanlarına sonradan eklenen sütunlar
    sutunlar = {r['name'] for r in con.execute("PRAGMA table_info(kullanicilar)")}
    for sutun, tanim in (('son_giris', 'REAL'), ('eposta', 'TEXT'), ('eposta_dogrulandi', 'INTEGER DEFAULT 0'),
                         ('oturum_surum', 'INTEGER DEFAULT 0'), ('avatar', 'TEXT')):
        if sutun not in sutunlar:
            con.execute(f"ALTER TABLE kullanicilar ADD COLUMN {sutun} {tanim}")
    if 'avatar' not in {r['name'] for r in con.execute("PRAGMA table_info(kuyruk)")}:
        con.execute("ALTER TABLE kuyruk ADD COLUMN avatar TEXT")
    con.executescript("""
        CREATE UNIQUE INDEX IF NOT EXISTS kullanicilar_eposta ON kullanicilar(eposta COLLATE NOCASE)
            WHERE eposta_dogrulandi = 1;
        CREATE TABLE IF NOT EXISTS jetonlar (
            ozet TEXT PRIMARY KEY, kullanici_id INTEGER NOT NULL, amac TEXT NOT NULL, eposta TEXT,
            son REAL NOT NULL, kullanildi INTEGER DEFAULT 0, olusturma REAL
        );
        CREATE TABLE IF NOT EXISTS zombi_oyuncular (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT UNIQUE COLLATE NOCASE NOT NULL, sifre_hash TEXT NOT NULL,
            avatar TEXT, oturum_surum INTEGER DEFAULT 0, yildiz INTEGER DEFAULT 0, seviye INTEGER DEFAULT 0,
            oldurme INTEGER DEFAULT 0, tamamlama INTEGER DEFAULT 0, olusturma REAL, son_giris REAL
        );
        CREATE TABLE IF NOT EXISTS zombi_ilerleme (
            oyuncu_id INTEGER NOT NULL, seviye INTEGER NOT NULL, yildiz INTEGER NOT NULL,
            en_iyi_sure REAL, en_az_hasar INTEGER, tamamlama INTEGER DEFAULT 1, tarih REAL,
            PRIMARY KEY (oyuncu_id, seviye)
        );
    """)


class _Islem:
    """`with islem() as con:` -> yazma kilidi alınmış işlem; hata olursa geri alınır."""
    def __enter__(self):
        self.con = baglanti()
        self.con.execute('BEGIN IMMEDIATE')
        return self.con

    def __exit__(self, tip, deger, iz):
        self.con.execute('ROLLBACK' if tip else 'COMMIT')
        return False


def islem():
    return _Islem()


# ---------------------------------------------------------------------
# Odalar
# ---------------------------------------------------------------------
def _ozet(o):
    return (o['tur'], int(o['bitti']), o['oyuncular']['beyaz']['ad'], o['oyuncular']['siyah']['ad'],
            o['oyuncular']['beyaz']['elo'], o['oyuncular']['siyah']['elo'], o['sure_ayari'], len(o['hamleler']))


def oda_ekle(con, oda_id, o):
    con.execute("INSERT INTO odalar (id, surum, durum, tur, bitti, beyaz_ad, siyah_ad, beyaz_elo, siyah_elo, "
                "sure_ayari, hamle_sayisi, guncelleme) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (oda_id, json.dumps(o, ensure_ascii=False), *_ozet(o), time.time()))


def oda_guncelle(oda_id, fn):
    """fn(oda) -> (sonuc, degisti). Oda kilitli işlem içinde okunur, değiştiyse sürümü artırılıp yazılır.
    Oda yoksa fn(None) çağrılır. Dönüş: (sonuc, surum)"""
    with islem() as con:
        satir = con.execute("SELECT surum, durum FROM odalar WHERE id = ?", (oda_id,)).fetchone()
        o = json.loads(satir['durum']) if satir else None
        surum = satir['surum'] if satir else 0
        sonuc, degisti = fn(o)
        if degisti and o is not None:
            surum += 1
            con.execute("UPDATE odalar SET surum = ?, durum = ?, tur = ?, bitti = ?, beyaz_ad = ?, siyah_ad = ?, "
                        "beyaz_elo = ?, siyah_elo = ?, sure_ayari = ?, hamle_sayisi = ?, guncelleme = ? WHERE id = ?",
                        (surum, json.dumps(o, ensure_ascii=False), *_ozet(o), time.time(), oda_id))
    if degisti and o is not None:
        with _onbellek_kilit:
            _onbellek[oda_id] = (surum, o)
        for kanca in degisim_kancalari:
            try:
                kanca(oda_id, surum)
            except Exception:
                pass
    return sonuc, surum


def oda_oku(oda_id):
    """(surum, oda) ya da (0, None). Sürüm değişmediyse JSON tekrar çözülmez."""
    satir = baglanti().execute("SELECT surum FROM odalar WHERE id = ?", (oda_id,)).fetchone()
    if not satir:
        return 0, None
    with _onbellek_kilit:
        kayit = _onbellek.get(oda_id)
    if kayit and kayit[0] == satir['surum']:
        return kayit
    satir = baglanti().execute("SELECT surum, durum FROM odalar WHERE id = ?", (oda_id,)).fetchone()
    if not satir:
        return 0, None
    kayit = (satir['surum'], json.loads(satir['durum']))
    with _onbellek_kilit:
        _onbellek[oda_id] = kayit
    return kayit


def canli_oyunlar(limit=20):
    sinir = time.time() - 15 * 60
    return [dict(r) for r in baglanti().execute(
        "SELECT id, tur, beyaz_ad, siyah_ad, beyaz_elo, siyah_elo, sure_ayari, hamle_sayisi FROM odalar "
        "WHERE bitti = 0 AND tur != 'bot' AND hamle_sayisi > 0 AND guncelleme > ? "
        "ORDER BY guncelleme DESC LIMIT ?", (sinir, limit))]


def temizlik():
    """Eski odaları, bağlantıları ve kuyruk kayıtlarını siler."""
    simdi = time.time()
    with islem() as con:
        eski = [r['id'] for r in con.execute("SELECT id FROM odalar WHERE guncelleme < ?", (simdi - ODA_OMRU,))]
        for oda_id in eski:
            con.execute("DELETE FROM odalar WHERE id = ?", (oda_id,))
            con.execute("DELETE FROM baglantilar WHERE oda = ?", (oda_id,))
        con.execute("DELETE FROM kuyruk WHERE son < ? AND oda IS NULL", (simdi - KUYRUK_SURESI,))
        con.execute("DELETE FROM kuyruk WHERE zaman < ?", (simdi - 3600,))
        con.execute("DELETE FROM olaylar WHERE zaman < ?", (simdi - OLAY_OMRU,))
        con.execute("DELETE FROM jetonlar WHERE son < ?", (simdi - 86400,))
    with _onbellek_kilit:
        for oda_id in eski:
            _onbellek.pop(oda_id, None)


# ---------------------------------------------------------------------
# Bağlantı (kim şu an sayfada)
# ---------------------------------------------------------------------
def nabiz(oda_id, taraf):
    """Oyuncu sayfada; en fazla 10 saniyede bir yazar."""
    simdi = time.time()
    con = baglanti()
    satir = con.execute("SELECT son FROM baglantilar WHERE oda = ? AND taraf = ?", (oda_id, taraf)).fetchone()
    if satir and simdi - satir['son'] < 10:
        return
    con.execute("INSERT INTO baglantilar (oda, taraf, son) VALUES (?, ?, ?) "
                "ON CONFLICT(oda, taraf) DO UPDATE SET son = excluded.son", (oda_id, taraf, simdi))


def ayril(oda_id, taraf):
    baglanti().execute("UPDATE baglantilar SET son = 0 WHERE oda = ? AND taraf = ?", (oda_id, taraf))


def baglanti_durumu(oda_id):
    sinir = time.time() - BAGLANTI_SURESI
    return {r['taraf']: r['son'] > sinir for r in
            baglanti().execute("SELECT taraf, son FROM baglantilar WHERE oda = ?", (oda_id,))}


# ---------------------------------------------------------------------
# Kullanıcılar
# ---------------------------------------------------------------------
def kullanici_ekle(ad, sifre_hash):
    try:
        with islem() as con:
            cur = con.execute("INSERT INTO kullanicilar (ad, sifre_hash, olusturma) VALUES (?, ?, ?)",
                              (ad, sifre_hash, time.time()))
            return cur.lastrowid
    except sqlite3.IntegrityError:
        return None


def sifre_yaz(kid, sifre_hash):
    """Şifreyi değiştirir ve oturum sürümünü artırır: o hesabın diğer cihazlardaki oturumları kapanır."""
    baglanti().execute("UPDATE kullanicilar SET sifre_hash = ?, oturum_surum = COALESCE(oturum_surum, 0) + 1 WHERE id = ?",
                       (sifre_hash, kid))


def avatar_yaz(kid, avatar):
    baglanti().execute("UPDATE kullanicilar SET avatar = ? WHERE id = ?", (avatar, kid))


def kullanici_eposta_ile(eposta):
    r = baglanti().execute("SELECT * FROM kullanicilar WHERE eposta = ? COLLATE NOCASE AND eposta_dogrulandi = 1",
                           (eposta,)).fetchone()
    return dict(r) if r else None


def eposta_dogrula(kid, eposta):
    """E-postayı hesaba bağlar. Başka bir hesapta doğrulanmışsa False."""
    try:
        with islem() as con:
            con.execute("UPDATE kullanicilar SET eposta = ?, eposta_dogrulandi = 1 WHERE id = ?", (eposta, kid))
        return True
    except sqlite3.IntegrityError:
        return False


def jeton_ekle(ozet, kid, amac, eposta, omur):
    simdi = time.time()
    con = baglanti()
    # Aynı amaçla bekleyen eski bağlantılar geçersiz olsun
    con.execute("UPDATE jetonlar SET kullanildi = 1 WHERE kullanici_id = ? AND amac = ? AND kullanildi = 0", (kid, amac))
    con.execute("INSERT INTO jetonlar (ozet, kullanici_id, amac, eposta, son, olusturma) VALUES (?, ?, ?, ?, ?, ?)",
                (ozet, kid, amac, eposta, simdi + omur, simdi))


def jeton_kullan(ozet, amac):
    """Geçerli, süresi dolmamış, kullanılmamış jetonu tüketir; satırı döndürür."""
    with islem() as con:
        r = con.execute("SELECT * FROM jetonlar WHERE ozet = ? AND amac = ? AND kullanildi = 0 AND son > ?",
                        (ozet, amac, time.time())).fetchone()
        if not r:
            return None
        con.execute("UPDATE jetonlar SET kullanildi = 1 WHERE ozet = ?", (ozet,))
        return dict(r)


def jeton_gecerli_mi(ozet, amac):
    r = baglanti().execute("SELECT 1 FROM jetonlar WHERE ozet = ? AND amac = ? AND kullanildi = 0 AND son > ?",
                           (ozet, amac, time.time())).fetchone()
    return r is not None


def kullanici_ad_ile(ad):
    r = baglanti().execute("SELECT * FROM kullanicilar WHERE ad = ?", (ad,)).fetchone()
    return dict(r) if r else None


def kullanici_id_ile(kid):
    r = baglanti().execute("SELECT * FROM kullanicilar WHERE id = ?", (kid,)).fetchone()
    return dict(r) if r else None


def liderlik(limit=50):
    return [dict(r) for r in baglanti().execute(
        "SELECT ad, avatar, elo, oyun, galibiyet, maglubiyet, beraberlik FROM kullanicilar "
        "WHERE oyun > 0 ORDER BY elo DESC, oyun DESC LIMIT ?", (limit,))]


# ---------------------------------------------------------------------
# Zombi Gecesi (hayatta kalma oyunu)
# ---------------------------------------------------------------------
def zombi_oyuncu_ekle(ad, sifre_hash, avatar):
    with islem() as con:
        if con.execute("SELECT 1 FROM zombi_oyuncular WHERE ad = ?", (ad,)).fetchone():
            return None
        cur = con.execute("INSERT INTO zombi_oyuncular (ad, sifre_hash, avatar, olusturma, son_giris) VALUES (?, ?, ?, ?, ?)",
                          (ad, sifre_hash, avatar, time.time(), time.time()))
        return cur.lastrowid


def zombi_oyuncu(oid=None, ad=None):
    if oid is not None:
        r = baglanti().execute("SELECT * FROM zombi_oyuncular WHERE id = ?", (oid,)).fetchone()
    else:
        r = baglanti().execute("SELECT * FROM zombi_oyuncular WHERE ad = ?", (ad,)).fetchone()
    return dict(r) if r else None


def zombi_son_giris(oid):
    with islem() as con:
        con.execute("UPDATE zombi_oyuncular SET son_giris = ? WHERE id = ?", (time.time(), oid))


def zombi_ilerleme(oid):
    """{seviye: yıldız} sözlüğü."""
    return {r['seviye']: r['yildiz'] for r in baglanti().execute(
        "SELECT seviye, yildiz FROM zombi_ilerleme WHERE oyuncu_id = ?", (oid,))}


def _zombi_ozet_guncelle(con, oid, oldurme=0):
    r = con.execute("SELECT COALESCE(SUM(yildiz), 0) AS y, COALESCE(MAX(seviye), 0) AS s, COALESCE(SUM(tamamlama), 0) AS t "
                    "FROM zombi_ilerleme WHERE oyuncu_id = ?", (oid,)).fetchone()
    con.execute("UPDATE zombi_oyuncular SET yildiz = ?, seviye = ?, tamamlama = ?, oldurme = oldurme + ? WHERE id = ?",
                (r['y'], r['s'], r['t'], oldurme, oid))


def zombi_seviye_kaydet(oid, seviye, yildiz, sure, hasar, oldurme):
    """Tamamlanan seviyeyi kaydeder (en iyi yıldız saklanır); güncel ilerlemeyi döndürür."""
    with islem() as con:
        con.execute("""
            INSERT INTO zombi_ilerleme (oyuncu_id, seviye, yildiz, en_iyi_sure, en_az_hasar, tarih) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(oyuncu_id, seviye) DO UPDATE SET
                yildiz = MAX(yildiz, excluded.yildiz), en_iyi_sure = MIN(en_iyi_sure, excluded.en_iyi_sure),
                en_az_hasar = MIN(en_az_hasar, excluded.en_az_hasar), tamamlama = tamamlama + 1, tarih = excluded.tarih
        """, (oid, seviye, yildiz, sure, hasar, time.time()))
        _zombi_ozet_guncelle(con, oid, oldurme)
    return zombi_ilerleme(oid)


def zombi_ilerleme_aktar(oid, ilerleme):
    """Kayıt sırasında cihazdaki ilerlemeyi hesaba aktarır ({seviye: yıldız}, 1'den başlayıp kesintisiz)."""
    if not ilerleme:
        return
    with islem() as con:
        for seviye, yildiz in ilerleme.items():
            con.execute("INSERT OR IGNORE INTO zombi_ilerleme (oyuncu_id, seviye, yildiz, tarih) VALUES (?, ?, ?, ?)",
                        (oid, seviye, yildiz, time.time()))
        _zombi_ozet_guncelle(con, oid)


def zombi_liderlik(limit=100):
    satirlar = [dict(r) for r in baglanti().execute(
        "SELECT id, ad, avatar, yildiz, seviye, oldurme FROM zombi_oyuncular WHERE seviye > 0 "
        "ORDER BY seviye DESC, yildiz DESC, oldurme DESC, id LIMIT ?", (limit,))]
    if satirlar:
        idler = [s['id'] for s in satirlar]
        yer = ','.join('?' * len(idler))
        seviyeler = {}
        for r in baglanti().execute(f"SELECT oyuncu_id, seviye, yildiz FROM zombi_ilerleme WHERE oyuncu_id IN ({yer})", idler):
            seviyeler.setdefault(r['oyuncu_id'], {})[r['seviye']] = r['yildiz']
        for s in satirlar:
            s['seviyeler'] = seviyeler.get(s['id'], {})
    return satirlar


def zombi_sira(oid):
    o = zombi_oyuncu(oid)
    if not o or not o['seviye']:
        return None
    r = baglanti().execute(
        "SELECT COUNT(*) AS n FROM zombi_oyuncular WHERE seviye > ? OR (seviye = ? AND (yildiz > ? OR (yildiz = ? AND "
        "(oldurme > ? OR (oldurme = ? AND id < ?)))))",
        (o['seviye'], o['seviye'], o['yildiz'], o['yildiz'], o['oldurme'], o['oldurme'], oid)).fetchone()
    return r['n'] + 1


# ---------------------------------------------------------------------
# Maçlar
# ---------------------------------------------------------------------
def mac_ekle(con, alanlar):
    sutunlar = ', '.join(alanlar)
    soru = ', '.join('?' for _ in alanlar)
    return con.execute(f"INSERT INTO maclar ({sutunlar}) VALUES ({soru})", tuple(alanlar.values())).lastrowid


def mac(mid):
    r = baglanti().execute("SELECT * FROM maclar WHERE id = ?", (mid,)).fetchone()
    return dict(r) if r else None


def kullanici_maclari(kid, limit=30):
    return [dict(r) for r in baglanti().execute(
        "SELECT id, beyaz_id, siyah_id, beyaz_ad, siyah_ad, sonuc, sebep, sure_ayari, tur, bot_zorluk, puanli, "
        "beyaz_degisim, siyah_degisim, tarih, length(san) - length(replace(san, ' ', '')) + 1 AS hamle "
        "FROM maclar WHERE beyaz_id = ? OR siyah_id = ? ORDER BY id DESC LIMIT ?", (kid, kid, limit))]


# ---------------------------------------------------------------------
# Yönetim paneli: olay kayıtları ve istatistikler
# ---------------------------------------------------------------------
def olay_ekle(tur, kullanici_id=None, ad=None, ziyaretci=None, cihaz=None, detay=None, con=None):
    try:
        (con or baglanti()).execute(
            "INSERT INTO olaylar (zaman, tur, kullanici_id, ad, ziyaretci, cihaz, detay) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (time.time(), tur, kullanici_id, ad, ziyaretci, cihaz, detay))
    except sqlite3.Error:
        pass   # kayıt tutulamaması oyunu asla bozmamalı


def ziyaret_yeni_mi(ziyaretci, sure=6 * 60 * 60):
    """Bu ziyaretçi son `sure` saniyede kaydedilmediyse True (aynı kişinin her sayfa yenilemesi sayılmasın)."""
    r = baglanti().execute("SELECT 1 FROM olaylar WHERE tur = 'ziyaret' AND ziyaretci = ? AND zaman > ? LIMIT 1",
                           (ziyaretci, time.time() - sure)).fetchone()
    return r is None


def son_giris_yaz(kid):
    baglanti().execute("UPDATE kullanicilar SET son_giris = ? WHERE id = ?", (time.time(), kid))


def olaylar(limit=300, tur=None, ara=None):
    sql, p = "SELECT * FROM olaylar WHERE 1=1", []
    if tur:
        sql += " AND tur = ?"; p.append(tur)
    if ara:
        sql += " AND (ad LIKE ? OR detay LIKE ?)"; p += [f"%{ara}%", f"%{ara}%"]
    sql += " ORDER BY id DESC LIMIT ?"; p.append(limit)
    return [dict(r) for r in baglanti().execute(sql, p)]


def kullanicilar_listesi():
    return [dict(r) for r in baglanti().execute(
        "SELECT id, ad, elo, oyun, galibiyet, maglubiyet, beraberlik, olusturma, son_giris, eposta_dogrulandi, "
        "eposta IS NOT NULL AND eposta != '' AS eposta_var FROM kullanicilar "
        "ORDER BY COALESCE(son_giris, olusturma) DESC")]


def istatistikler():
    con = baglanti()
    simdi = time.time()
    gun = simdi - 24 * 3600
    say = lambda sql, *p: con.execute(sql, p).fetchone()[0]
    return {
        'uye': say("SELECT COUNT(*) FROM kullanicilar"),
        'yeni_uye_24s': say("SELECT COUNT(*) FROM kullanicilar WHERE olusturma > ?", gun),
        'ziyaretci_24s': say("SELECT COUNT(DISTINCT ziyaretci) FROM olaylar WHERE tur = 'ziyaret' AND zaman > ?", gun),
        'ziyaretci_7g': say("SELECT COUNT(DISTINCT ziyaretci) FROM olaylar WHERE tur = 'ziyaret' AND zaman > ?", simdi - 7 * 86400),
        'oyun_24s': say("SELECT COUNT(*) FROM olaylar WHERE tur = 'oyun_basladi' AND zaman > ?", gun),
        'mac_toplam': say("SELECT COUNT(*) FROM maclar"),
        'cevrimici': say("SELECT COUNT(*) FROM baglantilar WHERE son > ?", simdi - BAGLANTI_SURESI),
        'aktif_oda': say("SELECT COUNT(DISTINCT oda) FROM baglantilar WHERE son > ?", simdi - BAGLANTI_SURESI),
        'kuyrukta': say("SELECT COUNT(*) FROM kuyruk WHERE oda IS NULL AND son > ?", simdi - KUYRUK_SURESI),
    }
