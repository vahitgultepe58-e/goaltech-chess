# 🤥 E zaten — arkadaşlar arası blöf ve bilgi oyunu

Küçük bir arkadaş grubu (ör. 4 kişi) için tarayıcıda oynanan blöf + bilgi oyunu.
**En önemli kural: gördüğünüz bir soru size bir daha asla gelmez.**

## Nasıl oynanır?

1. Ekrana zor ama **gerçek** bir soru gelir (ör. "Singapur'da 1992'den beri neyin satışı yasaktır?").
2. Herkes gizlice **inandırıcı bir yalan** yazar (varsayılan 45 sn). Gerçek cevabı yazan "Bu doğru cevap, yalan yaz!" uyarısı alır.
3. Yalanlar gerçek cevapla karıştırılır; herkes gerçek olduğunu düşündüğünü seçer (30 sn). Kendi yalanını seçemezsin.
4. Puan: gerçeği bulan **+1000**, yalanını seçen her kişi için **+500**. Aynı yalanı yazanlar birleşir, ikisi de puan alır.
5. Sonuçlar tek tek açılır ("Bu Ahmet'in yalanıydı, Vahit ve Ayşe kandı"), gerçek en son.
6. Varsayılan 7 tur (3/5/7/10/15 seçilebilir); **son tur 2 kat puan**. En çok puan kazanır.

## Tekrarsızlık

- Bir soru ekrana geldiği anda odadaki **herkes** için kalıcı olarak "görüldü" kaydedilir.
- Oyun başlarken sorular, odadaki **hiç kimsenin** görmediği sorulardan seçilir; kategoriler dengeli karıştırılır.
- Arkadaşların eklediği sorular var olanlara benziyorsa reddedilir; yazan kişiye o soru hiç gelmez.
- "Soru Havuzu" sekmesi her kategoride grubun ve senin görmediğin soru sayısını gösterir.
- Otomatik / yapay zekâ ile soru üretimi **yoktur**; sorular elle yazılmış bankadan (`kk_bankasi.py`) ve arkadaş sorularından gelir.

## Soru bankası

~430 elle seçilmiş soru: **futbol (~200: Süper Lig ve beş büyük lig oyuncuları, takımları, transferleri, Dünya Kupası tarihi, Avrupa kulüpleri, Türk futbolu, lakaplar, transferler,
kurallar, ilginç olaylar)**, garip yasaklar, hayvanlar, tarih, bilim, kelime ve marka adı kökenleri, coğrafya,
markalar ve oyunlar, yemek, genel. Yeni soru eklemek için `kk_bankasi.py`'ye satır eklemek ya da oyundaki
"Soru Ekle" sekmesini kullanmak yeterli.

## Davet

- Ana sayfada arkadaşlarını işaretleyip **Odayı kur** → onlara anında davet bildirimi gider (çevrimiçi olanlar 🟢).
- Oda içinden de davet gönderilebilir, ya da 5 haneli oda kodu / bağlantı paylaşılabilir.
- Oyun bitince **Rövanş** aynı oyuncularla yeni oda kurup herkese davet yollar.
- Yönetim sekmesinden bir **kayıt kodu** belirlenirse yalnızca kodu bilenler kayıt olabilir (oyunu sadece size kapatır).
  İlk kayıt olan kişi otomatik olarak yöneticidir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `kk_app.py` | Flask sunucusu ve API |
| `kk_oyun.py` | Oyun akışı (yalan → seçim → sonuç), puanlama |
| `kk_bankasi.py` | Soru bankası |
| `kk_sorular.py` | Cevap karşılaştırma, tekrarsız soru seçimi |
| `kk_depo.py` | SQLite veri katmanı |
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

## Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `YARISMA_DB` | Veritabanı yolu (varsayılan: `yarisma/yarisma.db`) |
| `YARISMA_SECRET` | Oturum anahtarı (yoksa `.gizli_anahtar` dosyasında üretilir) |
