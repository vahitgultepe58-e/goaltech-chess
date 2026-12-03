"""Claude ile yeni soru üretimi (isteğe bağlı).

Anahtar `ANTHROPIC_API_KEY` ortam değişkeninden ya da uygulama klasöründeki `anthropic_anahtar.txt`
dosyasından okunur. Anahtar yoksa oyun yine çalışır; yalnızca bu özellik kapalı olur.

Üretilen her soru, var olan TÜM sorularla (banka + ek sorular) karşılaştırılır; benzer bir soru
varsa atılır. Böylece yapay zekâ aynı bilgiyi tekrar sorsa bile oyuna girmez.
"""
import json
import os
import threading
import time

import kk_depo as depo
import kk_sorular as S

MODEL = 'claude-opus-5-5'
KLASOR = os.path.dirname(os.path.abspath(__file__))
_kilit = threading.Lock()
durum = {'calisiyor': False, 'son_mesaj': None, 'son_zaman': 0}

KATEGORI_KONULARI = {
    'cografya': 'dünya ve Türkiye coğrafyası: dağlar, nehirler, şehirler, iklim, adalar, sınırlar, doğal harikalar',
    'bayrak': 'bayraklar, ülke sembolleri, armalar, milli marşlar ve ülkelerin ulusal simgeleri',
    'tarih': 'Türk, Osmanlı, İslam ve dünya tarihi; antik uygarlıklar, savaşlar, antlaşmalar, liderler, icatların tarihi',
    'bilim': 'fizik, kimya, biyoloji, astronomi, tıp, insan vücudu, hayvanlar, bitkiler, yer bilimleri',
    'edebiyat': 'Türk ve dünya edebiyatı: yazarlar, şairler, romanlar, karakterler, akımlar, dizeler',
    'sanat': 'resim, heykel, mimari, klasik ve popüler müzik, Türk müziği, tiyatro, opera, bale',
    'sinema': 'Türk ve dünya sineması, diziler, oyuncular, yönetmenler, ödüller, animasyon, film karakterleri',
    'spor': 'futbol, basketbol, voleybol, olimpiyatlar, tenis, Formula 1, Türk sporcular, spor kuralları',
    'dil': 'Türkçe dil bilgisi, kelime kökenleri, deyimler, atasözleri, yazım kuralları, eş/zıt anlam, TDK',
    'genel': 'genel kültür: teknoloji, mutfak, mitoloji, markalar, ekonomi, uluslararası kurumlar, günlük hayat',
    'matematik': 'mantık bulmacaları, sayı bilmeceleri, geometri, olasılık, ünlü matematik problemleri',
}

SEMA = {
    'type': 'object',
    'properties': {
        'sorular': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'soru': {'type': 'string'},
                    'dogru': {'type': 'string'},
                    'yanlislar': {'type': 'array', 'items': {'type': 'string'}},
                },
                'required': ['soru', 'dogru', 'yanlislar'],
                'additionalProperties': False,
            },
        },
    },
    'required': ['sorular'],
    'additionalProperties': False,
}


def anahtar():
    a = os.environ.get('ANTHROPIC_API_KEY')
    if a:
        return a.strip()
    yol = os.path.join(KLASOR, 'anthropic_anahtar.txt')
    if os.path.exists(yol):
        with open(yol) as f:
            return f.read().strip() or None
    return None


def aktif_mi():
    if not anahtar():
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


def _mevcut_metinler(kategori):
    metinler = [s['metin'] for s in S.KATEGORI_HAVUZU.get(kategori, [])]
    metinler += [s['metin'] for s in depo.ek_sorular(sadece_aktif=False) if s['kategori'] == kategori]
    return metinler


def _istek(kategori, adet, ornekler, kacinilacak):
    import anthropic
    client = anthropic.Anthropic(api_key=anahtar())
    sistem = (
        'Sen Türkçe bir bilgi yarışması için soru yazan titiz bir editörsün. Yalnızca kesin, doğrulanabilir ve '
        'zamanla değişmeyen bilgileri sor. Her sorunun tek bir tartışmasız doğru cevabı olsun. Üç yanlış şık '
        'akla yatkın ama kesinlikle yanlış olsun ve doğru cevapla aynı türden olsun (ör. hepsi şehir adı). '
        'Şıklar kısa olsun (en fazla 6 kelime). "Hangisi değildir" tarzı soruları az kullan. Sorular farklı '
        'alt konulara dağılsın, kolay-orta-zor karışık olsun. Güncel olaylar, rekorlar, nüfus gibi değişebilen '
        'bilgileri sorma. Emin olmadığın hiçbir soruyu yazma.'
    )
    istem = (
        f'Kategori: {S.KATEGORILER[kategori][0]} — kapsam: {KATEGORI_KONULARI.get(kategori, "")}\n\n'
        f'Bu kategoride birbirinden tamamen farklı {adet} adet çoktan seçmeli soru yaz.\n\n'
        'Aşağıdaki sorular ZATEN VAR; bunları ya da aynı bilgiyi soran benzerlerini (ters çevrilmiş halleri dahil) '
        'kesinlikle yazma:\n' + '\n'.join('- ' + m for m in kacinilacak) + '\n\n'
        'Üslup için örnekler:\n' + '\n'.join('- ' + m for m in ornekler)
    )
    yanit = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=['server-side-fallback-2026-07-01'],
        fallbacks='default',
        output_config={'effort': 'medium', 'format': {'type': 'json_schema', 'schema': SEMA}},
        system=sistem,
        messages=[{'role': 'user', 'content': istem}],
    )
    if yanit.stop_reason == 'refusal':
        raise RuntimeError('Model isteği reddetti.')
    metin = next((b.text for b in yanit.content if b.type == 'text'), '')
    return json.loads(metin)['sorular']


def uret(kategori, adet=25):
    """Kategori için yeni sorular üretip veritabanına ekler. Eklenen soru sayısını döndürür."""
    if kategori not in S.KATEGORILER or kategori == 'arkadas':
        raise ValueError('Geçersiz kategori')
    import random
    mevcut = _mevcut_metinler(kategori)
    rng = random.Random()
    ornekler = rng.sample(mevcut, min(5, len(mevcut)))
    # Modelin aynı soruları yazmaması için yakın zamanda eklenenleri ve rastgele bir kesiti gönder
    kacinilacak = mevcut[-150:] + rng.sample(mevcut, min(150, len(mevcut)))
    kacinilacak = list(dict.fromkeys(kacinilacak))[:300]
    ham = _istek(kategori, adet, ornekler, kacinilacak)
    eklenen = 0
    for h in ham:
        metin = (h.get('soru') or '').strip()
        dogru = (h.get('dogru') or '').strip()
        yanlis = [y.strip() for y in h.get('yanlislar', []) if y and y.strip()]
        if not metin or not dogru or len(yanlis) < 3:
            continue
        if any(S.benzerlik(metin, m) > 0.6 for m in mevcut):
            continue                                  # benzer soru zaten var
        s = S.soru(kategori, metin, dogru, yanlis, kaynak='yapay_zeka')
        if not s:
            continue
        s['bilgi'] = 'ai:' + s['bilgi'].split(':', 1)[1]
        if depo.ek_soru_ekle(s, 'yapay_zeka'):
            mevcut.append(metin)
            eklenen += 1
    return eklenen


def arka_planda_uret(kategoriler, adet=25):
    """Birden fazla kategori için arka planda üretim başlatır (aynı anda tek iş)."""
    with _kilit:
        if durum['calisiyor']:
            return False
        durum['calisiyor'] = True

    def is_():
        toplam, hatalar = 0, []
        try:
            for k in kategoriler:
                try:
                    toplam += uret(k, adet)
                except Exception as e:  # noqa: BLE001 - kullanıcıya mesaj olarak gösterilir
                    hatalar.append(f'{k}: {e}')
        finally:
            durum['calisiyor'] = False
            durum['son_zaman'] = time.time()
            durum['son_mesaj'] = f'{toplam} yeni soru eklendi.' + (' Hatalar: ' + '; '.join(hatalar) if hatalar else '')
            try:
                import kk_oyun
                kk_oyun.ek_havuzu_yenile()
            except Exception:  # noqa: BLE001
                pass

    threading.Thread(target=is_, daemon=True).start()
    return True
