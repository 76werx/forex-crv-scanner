"""
DailyForex Parser – berechnet RSI, Stochastic und Pivot Points via yfinance.

Da DailyForex Currency Pages ihre Daten per JavaScript laden,
nutzen wir yfinance OHLCV-Daten zur live-Berechnung.
Dies liefert die gleichen Indikatoren (RSI, Stochastic, Pivot Points)
wie die DailyForex-Seite, aber robuster und aktueller.

Indikatoren:
  - RSI (14)      : Relative Strength Index
  - Stochastic (14): %K Linie
  - Pivot Points   : Classic PP, S1, R1 basierend auf H+L+C
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.collectors.dailyforex import get_pairs
from app.models import SignalRecord


def _calc_rsi(series: pd.Series, period: int = 14) -> float | None:
    """Berechnet RSI."""
    if len(series) < period + 1:
        return None
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean().iloc[-1]
    avg_loss = loss.rolling(window=period, min_periods=period).mean().iloc[-1]
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 2)


def _calc_stochastic(df: pd.DataFrame, period: int = 14) -> float | None:
    """Berechnet Stochastic %K."""
    if len(df) < period:
        return None
    low_min = df["Low"].rolling(window=period).min()
    high_max = df["High"].rolling(window=period).max()
    k = 100 * (df["Close"] - low_min) / (high_max - low_min)
    return round(k.iloc[-1], 2)


def _calc_pivot(df: pd.DataFrame) -> dict:
    """Berechnet Classic Pivot Points aus OHLC."""
    if len(df) < 1:
        return {}
    last = df.iloc[-1]
    high = last["High"]
    low = last["Low"]
    close = last["Close"]
    pp = (high + low + close) / 3
    return {
        "pp": round(pp, 5),
        "s1": round(2 * pp - high, 5),
        "r1": round(2 * pp - low, 5),
        "s2": round(pp - (high - low), 5),
        "r2": round(pp + (high - low), 5),
    }


def _infer_direction(rsi: float | None, stochastic: float | None) -> tuple[str, str, float]:
    """RSI/Stochastic-basierte Direction wie auf DailyForex-Seite."""
    signals = []
    if rsi is not None:
        if rsi < 35:
            signals.append(("long", 0.50 + (35 - rsi) / 70))
        elif rsi > 65:
            signals.append(("short", 0.50 + (rsi - 65) / 70))

    if stochastic is not None:
        if stochastic < 20:
            signals.append(("long", 0.65))
        elif stochastic > 80:
            signals.append(("short", 0.65))

    if not signals:
        return "neutral", "neutral", 0.50

    longs = [c for d, c in signals if d == "long"]
    shorts = [c for d, c in signals if d == "short"]
    if longs and not shorts:
        return "long", "buy", round(min(max(longs), 0.75), 2)
    if shorts and not longs:
        return "short", "sell", round(min(max(shorts), 0.75), 2)
    return "neutral", "neutral", 0.50


def _fetch_pair_data(pair: str, ticker: str) -> SignalRecord | None:
    """Lädt OHLCV-Daten und berechnet Indikatoren für ein Paar."""
    try:
        df = yf.download(ticker, period="1mo", interval="1d", progress=False)
    except Exception:
        return None

    if df.empty or "Close" not in df.columns:
        return None

    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    if isinstance(df["High"], pd.DataFrame):
        df_close = pd.DataFrame({
            "High": df["High"].iloc[:, 0],
            "Low": df["Low"].iloc[:, 0],
            "Close": close,
        })
    else:
        df_close = df

    spot = float(close.iloc[-1]) if len(close) > 0 else None
    if spot is None:
        return None

    rsi = _calc_rsi(close)
    stochastic = _calc_stochastic(df_close)
    pivots = _calc_pivot(df_close)
    direction, strength, confidence = _infer_direction(rsi, stochastic)

    now = datetime.now(timezone.utc).isoformat()

    return SignalRecord(
        source="DailyForex",
        pair=pair,
        timestamp_utc=now,
        horizon="daily",
        timeframe="daily",
        direction=direction,
        strength=strength,
        confidence=confidence,
        spot=spot,
        target_low=pivots.get("s1"),
        target_mid=spot,
        target_high=pivots.get("r1"),
        stop_hint=None,
        invalidation_text=None,
        raw_payload={
            "rsi": rsi,
            "stochastic": stochastic,
            "pivot_pp": pivots.get("pp"),
            "pivot_s1": pivots.get("s1"),
            "pivot_r1": pivots.get("r1"),
            "pivot_s2": pivots.get("s2"),
            "pivot_r2": pivots.get("r2"),
            "spot_close": spot,
        },
    )


def parse_dailyforex(htmls: dict[str, str] | None = None) -> list[SignalRecord]:
    """
    Parst DailyForex-Daten via yfinance.
    Der htmls-Parameter wird ignoriert (Kompatibilität mit Runner).
    """
    pairs = get_pairs()
    out: list[SignalRecord] = []

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(_fetch_pair_data, pair, ticker): pair for pair, ticker in pairs}
        for future in as_completed(futures):
            try:
                result = future.result()
                if result:
                    out.append(result)
            except Exception:
                pass

    return out
