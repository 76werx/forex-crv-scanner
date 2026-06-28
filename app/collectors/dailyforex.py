"""
DailyForex Collector – bereitet Pair-Liste für yfinance-basierte Indikatoren vor.

Da DailyForex Currency Pages die Daten per JavaScript laden,
greifen wir auf dieselben Rohdaten (OHLCV) via yfinance zu
und berechnen RSI, Stochastic und Pivot Points selbst.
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
