from app.http import fetch_html

WALLETINVESTOR_URL = "https://walletinvestor.com/forex-forecast"


def collect_walletinvestor_html() -> str:
    """Ruft die Forex Forecast Übersichtsseite von WalletInvestor ab."""
    return fetch_html(WALLETINVESTOR_URL, timeout=25)
