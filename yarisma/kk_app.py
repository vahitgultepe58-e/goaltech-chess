"""E zaten — arkadaşlar arası blöf ve bilgi oyunu (Flask sunucusu).

Çalıştırma:  python app.py   ->  http://localhost:5001
"""
import os
import re
import secrets
import time
from functools import wraps

from flask import Flask, jsonify, request, session, Response
from werkzeug.security import check_password_hash, generate_password_hash

import kk_depo as depo
import kk_oyun as O
import kk_sorular as S

KLASOR = os.path.dirname(os.path.abspath(__file__))
AVATARLAR = ['🦊', '🦁', '🐯', '🐺', '🐻', '🐼', '🐨', '🐸', '🐙', '🦉', '🦄', '🐲', '🐵', '🐧', '🐢', '🦈',
             '🐝', '🦋', '🐬', '🦅', '🐱', '🐶', '🐰', '🦔']
AD_DESENI = re.compile(r'^[A-Za-z0-9_çğıöşüÇĞİÖŞÜ]{2,20}$')


def _gizli_anahtar():
    a = os.environ.get('YARISMA_SECRET')
    if a:
        return a
    yol = os.path.join(KLASOR, '.gizli_anahtar')
    try:
        with open(yol) as f:
            return f.read().strip()
    except FileNotFoundError:
        a = secrets.token_hex(32)
        with open(yol, 'w') as f:
            f.write(a)
        return a


app = Flask(__name__)
app.config.update(SECRET_KEY=_gizli_anahtar(), SESSION_COOKIE_NAME='ezaten',
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 120)
app.json.sort_keys = False         # modlar/kategoriler tanımlandığı sırayla gitsin
depo.kur()


def hata(mesaj, kod=400):
    return jsonify({'ok': False, 'hata': mesaj}), kod


def tamam(**ek):
    return jsonify({'ok': True, **ek})


def veri():
    return request.get_json(silent=True) or {}


def ben():
    kid = session.get('kid')
    return depo.kullanici(kid) if kid else None


def giris_gerekli(fn):
    @wraps(fn)
    def sar(*a, **kw):
        k = ben()
        if not k:
            return hata('Giriş yapmalısın.', 401)
        depo.nabiz(k['id'])
        return fn(k, *a, **kw)
    return sar


def yonetici_gerekli(fn):
    @wraps(fn)
    def sar(*a, **kw):
        k = ben()
        if not k or not k['yonetici']:
            return hata('Yalnızca yönetici.', 403)
        return fn(k, *a, **kw)
    return sar


def kullanici_ozet(k):
    return {'id': k['id'], 'ad': k['ad'], 'avatar': k['avatar'], 'yonetici': bool(k['yonetici']),
            'cevrimici': depo.cevrimici_mi(k), 'oyun': k['oyun'], 'galibiyet': k['galibiyet'],
            'toplam_puan': k['toplam_puan'], 'bulma': k['dogru'], 'kanma': k['yanlis'],
            'kandirma': k['en_uzun_seri']}


# --- sayfa ----------------------------------------------------------------------------------------
@app.route('/')
def ana_sayfa():
    with open(os.path.join(KLASOR, 'index.html'), encoding='utf-8') as f:
        html = f.read()
    taban = (request.script_root or '') + '/'
    html = html.replace('__TABAN__', taban)
    return Response(html, mimetype='text/html', headers={'Cache-Control': 'no-cache'})


# --- hesap ----------------------------------------------------------------------------------------
@app.post('/api/kayit')
def kayit():
    d = veri()
    ad, sifre = (d.get('ad') or '').strip(), d.get('sifre') or ''
    if not AD_DESENI.match(ad):
        return hata('Kullanıcı adı 2-20 karakter olmalı (harf, rakam, _).')
    if len(sifre) < 4:
        return hata('Şifre en az 4 karakter olmalı.')
    kod = depo.ayar('kayit_kodu')
    if kod and depo.kullanicilar() and (d.get('kod') or '').strip() != kod:
        return hata('Davet kodu yanlış. Kodu grubundaki yöneticiden iste.')
    if depo.kullanici(ad=ad):
        return hata('Bu kullanıcı adı alınmış.')
    avatar = d.get('avatar') if d.get('avatar') in AVATARLAR else secrets.choice(AVATARLAR)
    kid = depo.kullanici_ekle(ad, generate_password_hash(sifre), avatar)
    session.permanent = True
    session['kid'] = kid
    return tamam(kullanici=kullanici_ozet(depo.kullanici(kid)))


@app.post('/api/giris')
def giris():
    d = veri()
    k = depo.kullanici(ad=(d.get('ad') or '').strip())
    if not k or not check_password_hash(k['sifre_hash'], d.get('sifre') or ''):
        return hata('Kullanıcı adı ya da şifre yanlış.')
    session.permanent = True
    session['kid'] = k['id']
    return tamam(kullanici=kullanici_ozet(k))


@app.post('/api/cikis')
def cikis():
    session.clear()
    return tamam()


@app.post('/api/profil')
@giris_gerekli
def profil(k):
    d = veri()
    alan = {}
    if d.get('avatar') in AVATARLAR:
        alan['avatar'] = d['avatar']
    if d.get('yeni_sifre'):
        if not check_password_hash(k['sifre_hash'], d.get('eski_sifre') or ''):
            return hata('Mevcut şifre yanlış.')
        if len(d['yeni_sifre']) < 4:
            return hata('Yeni şifre en az 4 karakter olmalı.')
        alan['sifre_hash'] = generate_password_hash(d['yeni_sifre'])
    depo.kullanici_guncelle(k['id'], **alan)
    return tamam(kullanici=kullanici_ozet(depo.kullanici(k['id'])))


@app.get('/api/ben')
def ben_api():
    k = ben()
    return tamam(kullanici=kullanici_ozet(k) if k else None, avatarlar=AVATARLAR,
                 kayit_kodu_gerekli=bool(depo.ayar('kayit_kodu')) and bool(depo.kullanicilar()))


# --- lobi özeti -------------------------------------------------------------------------------------
@app.get('/api/ozet')
@giris_gerekli
def ozet(k):
    arkadaslar = [kullanici_ozet(x) for x in depo.kullanicilar() if x['id'] != k['id']]
    aktif = []
    for o in depo.aktif_oyunlar(k['id']):
        p = next(p for p in o['oyuncular'] if p['id'] == k['id'])
        if not p['ayrildi']:
            aktif.append({'id': o['id'], 'durum': o['durum'],
                          'oyuncular': [x['ad'] for x in o['oyuncular']]})
    return tamam(kullanici=kullanici_ozet(k), arkadaslar=arkadaslar, davetler=depo.bekleyen_davetler(k['id']),
                 aktif_oyunlar=aktif)


@app.get('/api/sabitler')
def sabitler():
    return tamam(tur_sayilari=O.TUR_SAYILARI, yalan_sureleri=O.YALAN_SURELERI, secim_sureleri=O.SECIM_SURELERI,
                 kategoriler={k: {'ad': v[0], 'simge': v[1]} for k, v in S.KATEGORILER.items()})


# --- oyun -------------------------------------------------------------------------------------------
def _oyun_islem(oid, fn):
    """Oyunu kilitle, ilerlet, fn uygula. fn hata mesajı (str) döndürebilir."""
    def is_(oyun):
        O.ilerlet(oyun)
        return fn(oyun)
    oyun, sonuc = depo.oyun_degistir(oid, is_)
    return oyun, sonuc


@app.post('/api/oyun')
@giris_gerekli
def oyun_olustur(k):
    d = veri()
    o = O.yeni_oyun(k, d.get('ayar') or {})
    while depo.oyun_oku(o['id']):
        o['id'] = O._kod()
    depo.oyun_kaydet_yeni(o)
    for alici in d.get('davetliler') or []:
        if isinstance(alici, int) and alici != k['id'] and depo.kullanici(alici):
            depo.davet_ekle(o['id'], k['id'], alici)
    depo.eski_oyunlari_temizle()
    return tamam(oyun=O.gorunum(o, k['id']))


@app.get('/api/oyun/<oid>')
@giris_gerekli
def oyun_durum(k, oid):
    oyun, _ = _oyun_islem(oid.upper(), lambda o: None)
    if not oyun:
        return hata('Oyun bulunamadı.', 404)
    return tamam(oyun=O.gorunum(oyun, k['id']))


@app.post('/api/oyun/<oid>/katil')
@giris_gerekli
def oyun_katil(k, oid):
    def fn(o):
        return O.katil(o, k)
    oyun, mesaj = _oyun_islem(oid.upper(), fn)
    if not oyun:
        return hata('Bu kodla bir oyun yok.', 404)
    if mesaj:
        return hata(mesaj)
    depo.davet_kapat(oyun['id'], k['id'], 'kabul')
    return tamam(oyun=O.gorunum(oyun, k['id']))


@app.post('/api/oyun/<oid>/davet')
@giris_gerekli
def oyun_davet(k, oid):
    d = veri()
    oyun = depo.oyun_oku(oid.upper())
    if not oyun or not any(p['id'] == k['id'] for p in oyun['oyuncular']):
        return hata('Oyun bulunamadı.', 404)
    ids = d.get('kullanici_idleri') or ([d['kullanici_id']] if d.get('kullanici_id') else [])
    for alici in ids:
        if isinstance(alici, int) and depo.kullanici(alici) and alici != k['id']:
            depo.davet_ekle(oyun['id'], k['id'], alici)
    return tamam()


@app.post('/api/davet/<oid>/reddet')
@giris_gerekli
def davet_reddet(k, oid):
    depo.davet_kapat(oid.upper(), k['id'], 'red')
    return tamam()


def _kurucu_islem(k, oid, fn):
    def is_(o):
        if o['kurucu_id'] != k['id']:
            return 'Bunu yalnızca oyunu kuran yapabilir.'
        return fn(o)
    oyun, mesaj = _oyun_islem(oid.upper(), is_)
    if not oyun:
        return hata('Oyun bulunamadı.', 404)
    if mesaj:
        return hata(mesaj)
    return tamam(oyun=O.gorunum(oyun, k['id']))


@app.post('/api/oyun/<oid>/ayar')
@giris_gerekli
def oyun_ayar(k, oid):
    d = veri()
    return _kurucu_islem(k, oid, lambda o: 'Oyun başladı.' if o['durum'] != 'lobi' else O.ayar_guncelle(o, d))


@app.post('/api/oyun/<oid>/baslat')
@giris_gerekli
def oyun_baslat(k, oid):
    return _kurucu_islem(k, oid, lambda o: O.baslat(o))


def _oyuncu_islem(k, oid, fn):
    oyun, mesaj = _oyun_islem(oid.upper(), fn)
    if not oyun:
        return hata('Oyun bulunamadı.', 404)
    if mesaj:
        return hata(mesaj)
    return tamam(oyun=O.gorunum(oyun, k['id']))


@app.post('/api/oyun/<oid>/yalan')
@giris_gerekli
def oyun_yalan(k, oid):
    metin = veri().get('metin')
    return _oyuncu_islem(k, oid, lambda o: O.yalan_yaz(o, k['id'], metin))


@app.post('/api/oyun/<oid>/sec')
@giris_gerekli
def oyun_sec(k, oid):
    sid = veri().get('secenek')
    return _oyuncu_islem(k, oid, lambda o: O.sec(o, k['id'], sid))


@app.post('/api/oyun/<oid>/durt')
@giris_gerekli
def oyun_durt(k, oid):
    hedef = veri().get('kullanici_id')
    return _oyuncu_islem(k, oid, lambda o: O.durt(o, k['id'], hedef))


@app.post('/api/oyun/<oid>/devam')
@giris_gerekli
def oyun_devam(k, oid):
    return _oyuncu_islem(k, oid, lambda o: O.devam(o, k['id']))


@app.post('/api/oyun/<oid>/ayril')
@giris_gerekli
def oyun_ayril(k, oid):
    _oyun_islem(oid.upper(), lambda o: O.ayril(o, k['id']))
    return tamam()


@app.post('/api/oyun/<oid>/rovans')
@giris_gerekli
def oyun_rovans(k, oid):
    eski = depo.oyun_oku(oid.upper())
    if not eski or not any(p['id'] == k['id'] for p in eski['oyuncular']):
        return hata('Oyun bulunamadı.', 404)
    o = O.yeni_oyun(k, dict(eski['ayar']))
    depo.oyun_kaydet_yeni(o)
    for p in eski['oyuncular']:
        if p['id'] != k['id']:
            depo.davet_ekle(o['id'], k['id'], p['id'])
    return tamam(oyun=O.gorunum(o, k['id']))


# --- soru havuzu, geçmiş, sıralama ------------------------------------------------------------------
@app.get('/api/havuz')
@giris_gerekli
def havuz(k):
    """Her kategoride bu grubun (ya da yalnızca benim) henüz görmediği soru sayısı."""
    idler = [k['id']] if request.args.get('ben') else [x['id'] for x in depo.kullanicilar()]
    kalan = S.kalan_sayisi(depo.gorulen_bilgiler(idler), O.ek_havuz(), depo.devre_disi_bilgiler())
    return tamam(kategoriler={kat: {'ad': ad, 'simge': simge, 'kalan': kalan.get(kat, 0)}
                              for kat, (ad, simge) in S.KATEGORILER.items()},
                 gorulen=depo.gorulen_sayisi(k['id']), toplam=len(S.tum_sorular(O.ek_havuz())))


@app.get('/api/gecmis')
@giris_gerekli
def gecmis(k):
    sayfa = max(0, int(request.args.get('sayfa', 0) or 0))
    arama = (request.args.get('arama') or '')[:60]
    return tamam(sorular=depo.gorulen_gecmis(k['id'], sayfa, 50, arama))


@app.get('/api/siralama')
@giris_gerekli
def siralama(k):
    liste = [kullanici_ozet(x) for x in depo.kullanicilar()]
    liste.sort(key=lambda x: (-x['galibiyet'], -x['toplam_puan']))
    return tamam(liste=liste)


@app.get('/api/son-oyunlar')
@giris_gerekli
def son_oyunlar(k):
    liste = []
    for o in depo.son_oyunlar(k['id']):
        if (o.get('sonuc') or {}).get('iptal'):
            continue
        sira = O.siralama(o)
        liste.append({'id': o['id'], 'zaman': o.get('baslangic') or o['olusturma'],
                      'oyuncular': [{'ad': p['ad'], 'avatar': p['avatar'], 'puan': p['puan']} for p in sira],
                      'kazananlar': (o.get('sonuc') or {}).get('kazananlar', []), 'tur_sayisi': len(o['sorular'])})
    return tamam(liste=liste)


# --- arkadaş soruları ve bildirim -----------------------------------------------------------------
@app.post('/api/soru-ekle')
@giris_gerekli
def soru_ekle(k):
    d = veri()
    metin = ' '.join((d.get('metin') or '').split())
    cevap = ' '.join((d.get('cevap') or '').split())
    kabul = [x.strip() for x in str(d.get('kabul') or '').split('|') if x.strip()][:6]
    kategori = d.get('kategori') if d.get('kategori') in S.KATEGORILER else 'arkadas'
    if len(metin) < 10 or not cevap:
        return hata('Soru ve doğru cevap gerekli.')
    if len(metin) > 300 or len(cevap) > 60:
        return hata('Soru ya da cevap çok uzun (cevap kısa olmalı ki yalanların arasında sırıtmasın).')
    benzer = next((s for s in S.tum_sorular(O.ek_havuz()) if S.benzerlik(metin, s['metin']) > 0.9), None)
    if benzer:
        return hata('Bu soruya çok benzeyen bir soru zaten var: "' + benzer['metin'] + '"')
    bilgi = 'ark:' + S.bilgi_anahtari(metin)
    s = {'id': bilgi, 'bilgi': bilgi, 'kategori': kategori, 'metin': metin, 'dogru': cevap, 'yanlislar': kabul}
    if not depo.ek_soru_ekle(s, 'arkadas', k['id']):
        return hata('Bu soru zaten eklenmiş.')
    # Yazan kişi cevabı bildiği için bu soru ona (ve onun olduğu oyunlara) hiç gelmez
    depo.gorulen_ekle([(k['id'], bilgi, bilgi, kategori, metin, cevap, cevap, 1)])
    O.ek_havuzu_yenile()
    return tamam()


@app.post('/api/bildir')
@giris_gerekli
def bildir(k):
    d = veri()
    depo.bildirim_ekle(k['id'], (d.get('bilgi') or '')[:100], (d.get('metin') or '')[:400],
                       (d.get('dogru') or '')[:200], (d.get('neden') or '')[:400])
    return tamam()


# --- yönetim ----------------------------------------------------------------------------------------
@app.get('/api/yonetim')
@yonetici_gerekli
def yonetim(k):
    return tamam(bildirimler=depo.bildirimler(), ek=depo.ek_soru_sayilari(), kayit_kodu=depo.ayar('kayit_kodu') or '',
                 banka=len(S.BANKA),
                 kullanicilar=[kullanici_ozet(x) for x in depo.kullanicilar()])


@app.post('/api/yonetim/kayit-kodu')
@yonetici_gerekli
def yonetim_kod(k):
    depo.ayar_yaz('kayit_kodu', (veri().get('kod') or '').strip()[:40])
    return tamam()


@app.post('/api/yonetim/devre-disi')
@yonetici_gerekli
def yonetim_devre_disi(k):
    d = veri()
    if d.get('bilgi'):
        depo.devre_disi_birak(d['bilgi'])
        O.ek_havuzu_yenile()
    if d.get('bildirim_id'):
        depo.bildirim_coz(int(d['bildirim_id']))
    return tamam()


@app.post('/api/yonetim/bildirim-coz')
@yonetici_gerekli
def yonetim_bildirim_coz(k):
    depo.bildirim_coz(int(veri().get('id') or 0))
    return tamam()


@app.post('/api/yonetim/yonetici')
@yonetici_gerekli
def yonetim_yonetici(k):
    d = veri()
    hedef = depo.kullanici(int(d.get('kullanici_id') or 0))
    if not hedef or hedef['id'] == k['id']:
        return hata('Geçersiz kullanıcı.')
    depo.kullanici_guncelle(hedef['id'], yonetici=1 if d.get('yonetici') else 0)
    return tamam()


@app.post('/api/yonetim/sifre-sifirla')
@yonetici_gerekli
def yonetim_sifre(k):
    d = veri()
    hedef = depo.kullanici(int(d.get('kullanici_id') or 0))
    if not hedef:
        return hata('Kullanıcı yok.')
    yeni = secrets.token_hex(3)
    depo.kullanici_guncelle(hedef['id'], sifre_hash=generate_password_hash(yeni))
    return tamam(gecici_sifre=yeni)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5001)), debug=False, threaded=True)
