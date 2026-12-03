"""PythonAnywhere WSGI dosyası: satranç ve bilgi yarışması aynı adreste.

    https://KULLANICI.pythonanywhere.com/          -> Goaltech Chess
    https://KULLANICI.pythonanywhere.com/yarisma/  -> Kafa Kafaya (bilgi yarışması)

PythonAnywhere > Web sekmesindeki WSGI dosyasının içeriğini şununla değiştirin:

    import sys
    sys.path.insert(0, '/home/KULLANICI/goaltech-chess')
    from pythonanywhere_wsgi import application
"""
import os
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
for yol in (KOK, os.path.join(KOK, 'yarisma')):
    if yol not in sys.path:
        sys.path.insert(0, yol)

from werkzeug.middleware.dispatcher import DispatcherMiddleware  # noqa: E402

from kk_app import app as yarisma  # noqa: E402

try:
    from app import app as satranc  # noqa: E402
except Exception:                   # satranç yüklenemezse yarışma yine çalışsın
    satranc = yarisma

application = DispatcherMiddleware(satranc, {'/yarisma': yarisma})
