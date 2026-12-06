# 👑 Prenses Ablam

Tıp öğrencileri ve hekimler için **TUS yabancı dil / YÖKDİL Sağlık / YDS** hazırlık sitesi.

## İçerik
- **613 kelime**: son yıllardaki sağlık alanı sınav sorularında ve okuma parçalarında sık geçen akademik ve tıbbi kelimeler (Türkçe anlam, örnek cümle, eş anlamlılar, öncelik derecesi, sesli telaffuz)
- **Akıllı kartlar**: Leitner aralıklı tekrar sistemi
- **Kelime testi**: boşluk doldurma, İng→Tr, Tr→İng, eş anlamlı (yanlışlar "Zor listem"e eklenir)
- **Bağlaçlar** (54 grup) + otomatik bağlaç testi
- **Phrasal verb ve edat kalıpları**
- **Dilbilgisi özetleri** ve soru çözme ipuçları
- **Tıbbi ön ek / kök / son ekler**
- **Soru bankası**: YÖKDİL formatında açıklamalı özgün sorular (kelime, dilbilgisi, bağlaç, cümle tamamlama, çeviri, okuma, paragraf, anlam bütünlüğü)
- **İlerleme takibi** (tarayıcıda saklanır, yedek alınıp yüklenebilir)

## Yerelde çalıştırma
```bash
pip install -r requirements.txt
python app.py
```

## Testler
```bash
python -m unittest discover -s tests -v
```

## PythonAnywhere
WSGI dosyası:
```python
import sys
sys.path.insert(0, '/home/KULLANICI_ADI/prenses_ablam')
from app import app as application
```

## Yeni kelime / soru eklemek
- Kelimeler: `veri/kelimeler.py`
- Bağlaç, phrasal verb, edat, ekler, dilbilgisi, sınav rehberi: `veri/konular.py`
- Sorular: `veri/sorular.py`
