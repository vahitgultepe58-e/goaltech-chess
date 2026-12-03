# 🧠 Kafa Kafaya — arkadaşlar arası bilgi yarışması

Küçük bir arkadaş grubu (ör. 4 kişi) için tarayıcıda oynanan, davetli, çok modlu bilgi yarışması.
**En önemli kural: bir oyuncunun gördüğü bilgi ona bir daha asla sorulmaz.**

## Tekrarsızlık nasıl sağlanıyor?

- Her sorunun bir **bilgi anahtarı** vardır. Aynı bilgiyi soran farklı kalıplar aynı anahtarı taşır:
  "Fransa'nın başkenti neresidir?" ile "Paris hangi ülkenin başkentidir?" aynı bilgidir; birini gören diğerini de görmüş sayılır.
- Bir soru ekrana geldiği anda oyundaki **herkes** için "görüldü" olarak kaydedilir (cevap verilmese, oyuncu elense bile).
- Oyun için soru seçilirken o oyundaki **tüm oyuncuların** görmediği bir bilgi seçilir.
- Arkadaşların eklediği ya da yapay zekânın ürettiği sorular, var olan tüm sorularla kelime benzerliğine göre karşılaştırılır;
  benzerse kabul edilmez. Soruyu yazan kişi o soruyu "görmüş" sayılır.
- "Soru Havuzu" sekmesi her kategoride sana ve tüm gruba **kaç yeni bilgi kaldığını** gösterir; "Gördüklerim" sekmesinde
  gördüğün her soru, doğru cevabı ve senin cevabınla listelenir.

## Soru kaynakları

| Kaynak | Miktar |
|---|---|
| Veri tablolarından üretilen sorular (başkent, bayrak, kıta, para birimi, 81 il plaka/bölge/kıyı, elementler, gezegenler, SI birimleri, bilim insanları, 146 tarihi olay, 174 eser-yazar, tablolar, besteler, filmler, Dünya Kupası, Olimpiyatlar, atasözleri, deyimler, eş/zıt anlam, yazım) | ~2.600 soru |
| Elle yazılmış sorular (bilim, tarih, coğrafya, kültür-sanat, sinema, spor, genel kültür, teknoloji, mutfak, mitoloji) | ~550 soru |
| **Bitmeyen** sorular: zihinden matematik, "hangisi daha önce oldu" tarih sıralaması, "hangisi X kıtasında değil", plaka ve atom numarası karşılaştırmaları | sınırsız |
| Arkadaş soruları (Soru Ekle sekmesi) | sınırsız |
| Yapay zekâ (Claude) ile üretilen sorular — isteğe bağlı | sınırsız |

Toplamda **~2.460 farklı bilgi** + sınırsız üretken soru. Yapay zekâ açıksa, bir kategoride görmediğiniz bilgi sayısı 60'ın altına
düştüğünde oyun bitiminde o kategori için otomatik olarak yeni sorular üretilir.

## Oyun modları

| Mod | Kural |
|---|---|
| 🎯 Klasik | Herkese aynı sorular; doğru ve hızlı cevap daha çok puan (100 + hız bonusu, 3+ seri bonusu) |
| 🗂️ Kategori Savaşı | Sırayla bir oyuncu 3 kategoriden birini seçer, o kategoriden 3 soru gelir |
| ⚡ Yıldırım | 7 saniyelik sorular; yanlış cevap −50 |
| ❤️ Hayatta Kalma | 3 can; yanlış/boş cevap can götürür, son kalan kazanır |
| 🤝 Takım Maçı | Mavi – Kırmızı takımlar, puanlar toplanır |

Ayarlar: soru sayısı (5–50), süre (8–30 sn), kategoriler, jokerler (✂️ yarı yarıya, ⏱️ +10 sn, ✖️2 çift puan — her biri oyun başına 1 kez).
Tek kişi de başlatılabilir (antrenman; galibiyet sayılmaz ama görülen sorular yine kaydedilir).

## Davet

- Ana sayfada arkadaşlarını işaretleyip **Oyunu kur** → onlara anında davet bildirimi gider (çevrimiçi olanlar 🟢).
- Oda içinden de davet gönderilebilir, ya da 6 haneli oda kodu / bağlantı paylaşılabilir.
- Oyun bitince **Rövanş** aynı oyuncularla yeni oda kurup herkese davet yollar.
- Yönetim sekmesinden bir **kayıt kodu** belirlenirse yalnızca kodu bilenler kayıt olabilir (oyunu sadece size kapatır).
  İlk kayıt olan kişi otomatik olarak yöneticidir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `kk_app.py` | Flask sunucusu ve API |
| `kk_oyun.py` | Oyun akışı, modlar, puanlama, jokerler |
| `kk_sorular.py` | Soru bankası, üretken sorular, tekrarsız seçim |
| `kk_depo.py` | SQLite veri katmanı |
| `kk_yapay_zeka.py` | Claude ile soru üretimi (isteğe bağlı) |
| `kk_veri/` | Ülke, il, element, tarih, edebiyat, spor, dil verileri ve elle yazılmış sorular |
| `index.html` | Arayüz (tek sayfa, telefon uyumlu, açık/koyu tema) |
| `tests/` | Otomatik testler |

## Yerelde çalıştırma

```bash
cd yarisma
pip install -r requirements.txt
python kk_app.py
```

http://localhost:5001 adresini açın. Testler: `python -m unittest discover -s tests -v`

## PythonAnywhere'de yayınlama

Satranç ile aynı adreste çalışır: `https://KULLANICI.pythonanywhere.com/yarisma/`

1. Bash konsolunda: `cd ~/goaltech-chess && git pull` (repo yoksa `git clone https://github.com/vahitgultepe58-e/goaltech-chess.git`)
2. **Web** sekmesindeki WSGI dosyasının içeriğini şununla değiştirin:
   ```python
   import sys
   sys.path.insert(0, '/home/KULLANICI/goaltech-chess')
   from pythonanywhere_wsgi import application
   ```
3. **Reload**. Satranç `/` adresinde, yarışma `/yarisma/` adresinde açılır.

Yalnızca yarışmayı yayınlamak isterseniz WSGI dosyasında `sys.path.insert(0, '/home/KULLANICI/goaltech-chess/yarisma')`
ve `from wsgi import application` kullanın.

### Yapay zekâ ile soru üretimini açmak (isteğe bağlı)

1. Bash konsolunda: `pip install --user anthropic`
2. https://console.anthropic.com adresinden bir API anahtarı alın ve `~/goaltech-chess/yarisma/anthropic_anahtar.txt`
   dosyasına yazın (bu dosya git'e eklenmez) ya da WSGI dosyasında `os.environ['ANTHROPIC_API_KEY'] = '...'` tanımlayın.
3. Reload. Yönetim sekmesinde "Yapay zekâ ile yeni soru üret" bölümü açılır.

Not: PythonAnywhere ücretsiz hesaplarda dış bağlantılar izin listesiyle sınırlıdır; `api.anthropic.com` erişilemezse
üretim hata mesajı verir, oyunun geri kalanı etkilenmez.

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `YARISMA_DB` | Veritabanı yolu (varsayılan: `yarisma/yarisma.db`) |
| `YARISMA_SECRET` | Oturum anahtarı (yoksa `.gizli_anahtar` dosyasında üretilir) |
| `ANTHROPIC_API_KEY` | Yapay zekâ ile soru üretimi için |
