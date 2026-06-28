from app.http import fetch_html

LITEFINANCE_RATES_URL = "https://www.litefinance.org/trading/forex-rates/"


def collect_litefinance_html() -> str:
    """Ruft die Live Forex Rates Seite von LiteFinance ab."""
    return fetch_html(LITEFINANCE_RATES_URL, timeout=20)
