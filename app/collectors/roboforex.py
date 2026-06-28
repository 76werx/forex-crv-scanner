"""
RoboForex Collector – ruft den aktuellsten Trade Ideas Artikel ab.

Die Trade Ideas Seite enthält strukturierte Handelssignale mit
Entry, Target und Stop-Levels für 3+ Pairs pro Tag.
"""

from app.http import fetch_html
import re

ROBOFOREX_FORECAST_URL = "https://roboforex.com/beginners/analytics/forex-forecast/"

# Pair-Name Mapping für Trade Ideas (WI vs unser Format)
PAIR_URL_MAP = {}


def collect_roboforex_html() -> str:
    """Ruft die Haupt-Forecast-Seite ab und extrahiert den neuesten Trade-Ideas-Link."""
    try:
        html = fetch_html(ROBOFOREX_FORECAST_URL, timeout=20)
    except Exception:
        return ""

    # Finde den neuesten "Top 3 trade ideas" Link
    m = re.search(
        r'href="(/beginners/analytics/forex-forecast/trade-ideas/top-trade-ideas-\d{4}-\d{2}-\d{2}/)"',
        html,
    )
    if not m:
        return ""

    article_url = f"https://roboforex.com{m.group(1)}"
    return fetch_html(article_url, timeout=20)
