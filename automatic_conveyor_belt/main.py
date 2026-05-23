"""Hlavní vstupní bod aplikace pro třídění a počítání matic.

Spusť: python3 main.py
Web: http://0.0.0.0:5000
"""

from app.web.api import create_app

if __name__ == "__main__":
    flask_app = create_app()
    flask_app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
