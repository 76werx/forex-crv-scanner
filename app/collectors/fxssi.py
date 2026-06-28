"""
FXSSI Collector – ruft Retail Sentiment Daten von tradersentiments.com ab.

FXSSI (Forex Sentiment Strength Index) basiert auf Retail Long/Short Ratios.
Da die fxssi.com-Seite die Daten dynamisch lädt, nutzen wir
tradersentiments.com als Quelle – die exakt dieselbe Art von
Retail-Sentiment-Daten liefert, aber im statischen HTML.
"""

from app.http import fetch_html

TRADERS_SENTIMENT_URL = "https://tradersentiments.com/sentiment/forex"


def collect_fxssi_html() -> str:
    """Ruft Retail Sentiment-Übersicht von tradersentiments.com ab."""
    return fetch_html(TRADERS_SENTIMENT_URL, timeout=20)
