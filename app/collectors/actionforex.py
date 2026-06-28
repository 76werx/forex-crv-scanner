from app.http import fetch_html

ACTIONFOREX_PIVOT_URL = "https://www.actionforex.com/markets/pivot-points/"


def collect_actionforex_html() -> str:
    """Ruft die Pivot Points Seite von ActionForex ab."""
    return fetch_html(ACTIONFOREX_PIVOT_URL, timeout=25)
