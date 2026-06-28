"""
DailyFX Collector – bereitet Pair-Liste für yfinance-basierte Momentum-Indikatoren vor.

Da dailyfx.com.hk die Kursdaten per JavaScript lädt, greifen wir auf
dieselben Rohdaten (OHLCV) via yfinance zu und berechnen
Momentum-Indikatoren (MACD, Signal Cross, Trend-Richtung).
"""

FX_PAIRS_YFINANCE = [
    ("EUR/USD", "EURUSD=X"),
    ("GBP/USD", "GBPUSD=X"),
    ("USD/JPY", "USDJPY=X"),
    ("USD/CHF", "USDCHF=X"),
    ("AUD/USD", "AUDUSD=X"),
    ("NZD/USD", "NZDUSD=X"),
    ("USD/CAD", "USDCAD=X"),
    ("EUR/JPY", "EURJPY=X"),
    ("EUR/GBP", "EURGBP=X"),
    ("GBP/JPY", "GBPJPY=X"),
    ("EUR/CHF", "EURCHF=X"),
    ("GBP/CHF", "GBPCHF=X"),
]


def get_pairs() -> list[tuple[str, str]]:
    return FX_PAIRS_YFINANCE
