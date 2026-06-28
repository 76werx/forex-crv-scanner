"""
DailyFX Parser – berechnet MACD + Trend-Indikatoren via yfinance.

DailyFX (IG Group) war bekannt für technische Momentum-Analyse.
Da die Seite geschlossen wurde, berechnen wir die Indikatoren live:

  - MACD (12, 26, 9): Momentum + Signal Cross
  - EMA Trend: 20er vs 50er EMA (Trendrichtung)
  - Direction aus MACD Histogramm + Trend
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.collectors.dailyfx import get_pairs
from app.models import SignalRecord


def _calc_macd(close: pd.Series) -> dict | None:
    """Berechnet MACD (12, 26, 9) und Signal Cross."""
    if len(close) < 26:
        return None
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal = macd_line.ewm(span=9, adjust=False).mean()
    histogram = macd_line - signal
    return {
        "macd": round(float(macd_line.iloc[-1]), 5),
        "signal": round(float(signal.iloc[-1]), 5),
        "histogram": round(float(histogram.iloc[-1]), 5),
        "hist_prev": round(float(histogram.iloc[-2]), 5) if len(histogram) > 1 else 0,
    }


def _calc_ema_trend(close: pd.Series) -> dict:
    """Berechnet 20er/50er EMA für Trendrichtung."""
    ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1] if len(close) >= 20 else close.iloc[-1]
    ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1] if len(close) >= 50 else close.iloc[-1]
    return {
        "ema20": round(float(ema20), 5),
        "ema50": round(float(ema50), 5),
        "trend": "long" if ema20 > ema50 else "short",
    }


def _infer_direction(macd: dict | None, trend: dict) -> tuple[str, str, float]:
    """Kombiniert MACD Cross + Trend zu Direction/Confidence."""
    signals = []

    # MACD Histogram Momentum
    if macd:
        if macd["histogram"] > 0 and macd["histogram"] > macd["hist_prev"]:
            signals.append(("long", 0.65))
        elif macd["histogram"] < 0 and macd["histogram"] < macd["hist_prev"]:
            signals.append(("short", 0.65))

        # MACD Line Cross
        if macd["macd"] > macd["signal"] and (macd["hist_prev"] <= 0 or abs(macd["histogram"] - macd["hist_prev"]) > 0.00001):
            signals.append(("long", 0.70))
        elif macd["macd"] < macd["signal"] and (macd["hist_prev"] >= 0 or abs(macd["histogram"] - macd["hist_prev"]) > 0.00001):
            signals.append(("short", 0.70))

    # EMA Trend
    if trend["trend"] == "long":
        signals.append(("long", 0.55))
    else:
        signals.append(("short", 0.55))

    if not signals:
        return "neutral", "neutral", 0.50

    longs = [c for d, c in signals if d == "long"]
    shorts = [c for d, c in signals if d == "short"]

    avg_long = sum(longs) / len(longs) if longs else 0
    avg_short = sum(shorts) / len(shorts) if shorts else 0

    if avg_long > avg_short:
        conf = round(min(0.80, avg_long + 0.05 * (len(longs) > len(shorts))), 2)
        return "long", "buy", conf
    elif avg_short > avg_long:
        conf = round(min(0.80, avg_short + 0.05 * (len(shorts) > len(longs))), 2)
        return "short", "sell", conf
    return "neutral", "neutral", 0.50


def _fetch_pair(pair: str, ticker: str) -> SignalRecord | None:
    """Berechnet Momentum-Indikatoren für ein Paar via yfinance."""
    try:
        df = yf.download(ticker, period="2mo", interval="1d", progress=False)
    except Exception:
        return None

    if df.empty:
        return None

    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]

    spot = float(close.iloc[-1])
    macd = _calc_macd(close)
    trend = _calc_ema_trend(close)
    direction, strength, confidence = _infer_direction(macd, trend)

    now = datetime.now(timezone.utc).isoformat()

    return SignalRecord(
        source="DailyFX",
        pair=pair,
        timestamp_utc=now,
        horizon="daily",
        timeframe="daily",
        direction=direction,
        strength=strength,
        confidence=confidence,
        spot=spot,
        target_low=None,
        target_mid=spot,
        target_high=None,
        stop_hint=None,
        invalidation_text=None,
        raw_payload={
            "macd": macd.get("macd") if macd else None,
            "signal": macd.get("signal") if macd else None,
            "histogram": macd.get("histogram") if macd else None,
            "trend": trend["trend"],
            "ema20": trend["ema20"],
            "ema50": trend["ema50"],
        },
    )


def parse_dailyfx(html: str | None = None) -> list[SignalRecord]:
    """
    Parst DailyFX-Daten via yfinance (Momentum-Indikatoren).
    html-Parameter wird ignoriert (Kompatibilität mit Runner).
    """
    pairs = get_pairs()
    out: list[SignalRecord] = []

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(_fetch_pair, pair, ticker): pair for pair, ticker in pairs}
        for future in as_completed(futures):
            try:
                result = future.result()
                if result:
                    out.append(result)
            except Exception:
                pass

    return out
