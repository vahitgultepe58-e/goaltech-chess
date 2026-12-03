"""Yalnızca bilgi yarışmasını yayınlamak için WSGI girişi (kök adreste)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kk_app import app as application  # noqa: E402,F401
