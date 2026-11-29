# Goaltech Chess

Tarayıcıda oynanan çok oyunculu satranç: çevrimiçi eşleşme, puanlı oyunlar (Elo), bilgisayara karşı oyun,
arkadaşla davet linkiyle oyun, izleyici modu, sohbet ve maç tekrarı.

## Özellikler

- **Rakip Bul:** süre seçerek (1+0 … 15+10) çevrimiçi biriyle eşleşme, bekleyen oyuncular listesi, canlı oyunları izleme
- **Hesaplar ve Elo:** kayıt/giriş, iki üye arasındaki lobi oyunları puanlıdır; liderlik tablosu, profil, maç geçmişi
- **Maç tekrarı:** kaydedilen her maç hamle hamle izlenebilir
- **Bot:** Kolay / Orta / Zor (alfa-beta arama), beraberlik teklifine cevap verir
- **Arkadaşla oyun:** davet linki; geri alma ve rövanş rakibin onayıyla
- **Kurallar:** rok, geçerken alma, terfi, şah-mat, pat, 50 hamle, 3 tekrar, yetersiz materyal (perft testli)
- **Satranç saati:** hamle başına ek süre, süre bitimi, puanlı oyunda ilk hamle yapılmazsa iptal
- **Teslim ol, beraberlik teklifi, hamle listesi (SAN), ses, tahtayı çevirme**
- **Gerçek zamanlı:** sunucu destekliyorsa WebSocket, desteklemiyorsa otomatik yoklama

## Zombi Gecesi (hayatta kalma)

`/zombi` adresinde, yukarıdan bakışlı karanlık bir zombi hayatta kalma oyunu.

- Zombiler **dalga dalga** gelir; her dalgada çoğalır ve güçlenir (yürüyen, koşucu, asit tüküren, dev)
- Gece karanlığında sadece **fenerin** aydınlattığı yer görünür; karanlıkta zombilerin kırmızı gözleri parlar
- Başlangıçta bıçak ve az mermili tabanca vardır; yerdeki **silahları** (Uzi, Pompalı, Tüfek), **mermileri**,
  **ilk yardım çantalarını** ve **bombaları** üzerinden geçerek toplarsın. Sandıklardan ve dev zombilerden de eşya çıkar
- Şarjör ve mermi türleri (hafif, saçma, ağır), doldurma (R), bomba (G)
- Zorluk: Kolay / Orta / Zor
- Klavye + fare ve telefonda çift joystick (sol: hareket, sağ: nişan + ateş, dokununca en yakın zombiye nişan)
- Giriş yapmış oyuncuların **rekorları** sunucuda saklanır, sıralama tablosu vardır

Oyun tamamen tarayıcıda çalışır (WebSocket gerekmez); sunucu yalnızca sonucu kaydeder, bu yüzden PythonAnywhere'de sorunsuz çalışır.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `app.py` | Flask sunucusu ve API |
| `kurallar.py` | Satranç kuralları ve notasyon |
| `bot.py` | Yapay zeka |
| `oyun.py` | Oyun akışı ve satranç saati |
| `depo.py` | SQLite veritabanı |
| `eposta.py` | E-posta gönderimi |
| `yonetim.html` | Yönetim paneli |
| `index.html` | Arayüz |
| `zombi.html` | Zombi Gecesi oyunu (canvas) |
| `tests/` | Otomatik testler |

## Yerelde çalıştırma

```bash
pip install -r requirements.txt
python app.py
```

Tarayıcıda http://localhost:5000 adresini açın.

## Testler

```bash
python -m unittest discover -s tests -v
```

## PythonAnywhere'de yayınlama

1. `app.py`, `kurallar.py`, `bot.py`, `oyun.py`, `depo.py`, `eposta.py`, `index.html`, `zombi.html` ve `yonetim.html` dosyalarını **aynı klasöre** yükleyin.
2. **Web** sekmesindeki WSGI dosyasında uygulamanın `from app import app as application` şeklinde yüklendiğinden emin olun.
3. **Reload** düğmesine basın.

PythonAnywhere WebSocket desteklemediği için oyun otomatik olarak yoklama ile çalışır. Veritabanı (`goaltech_chess.db`)
ve oturum anahtarı (`.gizli_anahtar`) ilk çalıştırmada aynı klasörde otomatik oluşturulur.

## WebSocket destekli platformda yayınlama (Render, Railway vb.)

`Procfile` ve `render.yaml` hazırdır. Önemli noktalar:

- **Tek worker, çok thread** ile çalıştırın (`--workers 1 --threads 64`): anlık bildirimler aynı işlem içinde dağıtılır.
- Veritabanını kalıcı bir diske koyun: `GOALTECH_DB=/kalici/disk/goaltech_chess.db`
- `GOALTECH_SECRET` ortam değişkenine uzun, rastgele bir değer verin.

## Yönetim paneli

`/yonetim` adresi, `yoneticiler.txt` dosyasında (her satıra bir kullanıcı adı) ya da `GOALTECH_YONETICILER`
ortam değişkeninde (virgülle ayrılmış) adı geçen hesaplara açıktır. Ziyaret, kayıt, giriş, oyun ve şifre
olaylarını; üyeleri ve şu an açık odaları gösterir. IP adresi saklanmaz, kayıtlar 90 gün sonra silinir.
Şifresini unutan ve e-postası olmayan kullanıcıya panelden geçici şifre verilebilir.

## E-posta (şifre sıfırlama ve e-posta doğrulama)

`eposta_ayar.ornek.json` dosyasını `eposta_ayar.json` adıyla kopyalayıp doldurun (bu dosya gizlidir, git'e eklenmez).
Gmail için:

1. Oyun için kullanılacak Gmail hesabında **2 adımlı doğrulamayı** açın.
2. https://myaccount.google.com/apppasswords adresinden bir **uygulama şifresi** oluşturun.
3. `kullanici` alanına Gmail adresini, `sifre` alanına bu 16 haneli uygulama şifresini yazın.

E-posta ayarlanmadıysa oyun çalışmaya devam eder; sadece e-posta doğrulama ve "Şifremi unuttum" kapalı olur.

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `GOALTECH_DB` | Veritabanı dosyasının yolu (varsayılan: uygulama klasörü) |
| `GOALTECH_SECRET` | Oturum çerezlerini imzalayan gizli anahtar (yoksa dosyada üretilir) |
| `GOALTECH_YONETICILER` | Yönetim paneline erişebilen kullanıcı adları (virgülle) |
| `GOALTECH_SMTP_SUNUCU`, `_PORT`, `_KULLANICI`, `_SIFRE`, `_GONDEREN` | E-posta ayarları (`eposta_ayar.json` yerine) |
| `GOALTECH_WAL` | `1` ise SQLite WAL modu (yerel diskte daha hızlı; ağ diskinde kullanmayın) |
| `PORT` | Sunucu portu (`python app.py` için) |
