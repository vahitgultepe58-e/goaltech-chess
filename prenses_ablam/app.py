"""Prenses Ablam — TUS / YÖKDİL Sağlık / YDS İngilizce çalışma sitesi (Flask).

PythonAnywhere WSGI dosyasında:
    import sys
    sys.path.insert(0, '/home/KULLANICI_ADI/prenses_ablam')
    from app import app as application
"""
import os

from flask import Flask, jsonify, render_template

from veri.kelimeler import kelime_listesi
from veri.konular import BAGLACLAR, DILBILGISI, EDATLAR, PHRASAL, SINAV_REHBERI, TIBBI_EKLER
from veri.sorular import SORULAR

KLASOR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(KLASOR, "templates"),
            static_folder=os.path.join(KLASOR, "static"))
app.json.ensure_ascii = False


def tum_veri():
    return {
        "kelimeler": kelime_listesi(),
        "baglaclar": [dict(zip(("baglac", "grup", "tr", "yapi", "ornek"), b)) for b in BAGLACLAR],
        "phrasal": [dict(zip(("en", "tr", "ornek"), p)) for p in PHRASAL],
        "edatlar": [dict(zip(("en", "tr", "ornek"), e)) for e in EDATLAR],
        "ekler": [dict(zip(("ek", "tur", "anlam", "ornek"), e)) for e in TIBBI_EKLER],
        "dilbilgisi": DILBILGISI,
        "rehber": SINAV_REHBERI,
        "sorular": [dict(s, id=i + 1) for i, s in enumerate(SORULAR)],
    }


VERI = tum_veri()


@app.route("/")
def ana_sayfa():
    return render_template("index.html", sayilar={
        "kelime": len(VERI["kelimeler"]),
        "baglac": len(VERI["baglaclar"]),
        "phrasal": len(VERI["phrasal"]) + len(VERI["edatlar"]),
        "soru": len(VERI["sorular"]),
        "ek": len(VERI["ekler"]),
    })


@app.route("/api/veri")
def api_veri():
    yanit = jsonify(VERI)
    yanit.headers["Cache-Control"] = "public, max-age=3600"
    return yanit


@app.route("/saglik")
def saglik():
    return {"durum": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
