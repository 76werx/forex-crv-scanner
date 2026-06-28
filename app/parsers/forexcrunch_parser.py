"""
Forex Crunch Parser – berechnet Volatilitäts-Indikatoren via yfinance.

  - Bollinger Bands (20, 2): Upper/Lower/Middle, Bandbreite, %B
  - ATR (14): Average True Range (Volatilität)
  - Direction: Aus Bruch der BB-Bänder (oversold/overbought)

Logik:
  Price > Upper Band → overbought → short Signal
  Price < Lower Band → oversold → long Signal
  BB-Breite > 20-Tage-Schnitt → erhöhte Volatilität → stärkeres Signal
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.collectors.forexcrunch import get_pairs
from app.models import SignalRecord


def _calc_bollinger(close: pd.Series, period: int = 20, std_dev: int = 2) -> dict | None:
    """Berechnet Bollinger Bands + %B."""
    if len(close) < period:
        return None
    ma = close.rolling(window=period).mean()
    std = close.rolling(window=period).std()
    upper = ma + std_dev * std
    lower = ma - std_dev * std
    last_close = float(close.iloc[-1])
    last_upper = float(upper.iloc[-1])
    last_lower = float(lower.iloc[-1])
    last_ma = float(ma.iloc[-1])
    bb_width = last_upper - last_lower
    bb_pct_b = (last_close - last_lower) / (last_upper - last_lower) if bb_width > 0 else 0.5
    avg_width = (upper - lower).rolling(window=period).mean().iloc[-1] if len(close) >= period * 2 else bb_width
    return {
        "upper": round(last_upper, 5),
        "middle": round(last_ma, 5),
        "lower": round(last_lower, 5),
        "width": round(bb_width, 5),
        "pct_b": round(float(bb_pct_b), 4),
        "width_ratio": round(bb_width / float(avg_width), 4) if float(avg_width) > 0 else 1.0,
    }


def _calc_atr(df, period: int = 14) -> float | None:
    """Berechnet Average True Range."""
    if len(df) < period + 1:
        return None
    high = df["High"] if isinstance(df["High"], pd.Series) else df["High"].iloc[:, 0]
    low = df["Low"] if isinstance(df["Low"], pd.Series) else df["Low"].iloc[:, 0]
    close = df["Close"] if isinstance(df["Close"], pd.Series) else df["Close"].iloc[:, 0]
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean().iloc[-1]
    return round(float(atr), 5)


def _infer_direction(bb: dict | None, atr: float | None, spot: float) -> tuple[str, str, float]:
    """Direction aus Bollinger Band Position + ATR-Volatilität."""
    if bb is None:
        return "neutral", "neutral", 0.50

    pct_b = bb["pct_b"]
    vola_boost = min(1.0, bb.get("width_ratio", 1.0))

    if pct_b > 1.0:
        # Price über Upper Band = overbought
        conf = round(min(0.80, 0.55 + (pct_b - 1.0) * 0.5 * vola_boost), 2)
        return "short", "sell", conf
    elif pct_b < 0.0:
        # Price unter Lower Band = oversold
        conf = round(min(0.80, 0.55 + (0.0 - pct_b) * 0.5 * vola_boost), 2)
        return "long", "buy", conf
    elif pct_b > 0.8:
        # Nahe Upper Band = leicht bearish
        conf = round(min(0.60, 0.50 + (pct_b - 0.8) * 0.5), 2)
        return "short", "sell", conf
    elif pct_b < 0.2:
        # Nahe Lower Band = leicht bullish
        conf = round(min(0.60, 0.50 + (0.2 - pct_b) * 0.5), 2)
        return "long", "buy", conf

    return "neutral", "neutral", 0.50


def _fetch_pair(pair: str, ticker: str) -> SignalRecord | None:
    """Berechnet Volatilitäts-Indikatoren für ein Paar."""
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
    bb = _calc_bollinger(close)
    atr = _calc_atr(df)
    direction, strength, confidence = _infer_direction(bb, atr, spot)

    now = datetime.now(timezone.utc).isoformat()

    return SignalRecord(
        source="ForexCrunch",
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
            "bb_upper": bb["upper"] if bb else None,
            "bb_middle": bb["middle"] if bb else None,
            "bb_lower": bb["lower"] if bb else None,
            "bb_pct_b": bb["pct_b"] if bb else None,
            "bb_width": bb["width"] if bb else None,
            "atr": atr,
        },
    )


def parse_forexcrunch(html: str | None = None) -> list[SignalRecord]:
    """Parst ForexCrunch Volatilitäts-Daten via yfinance."""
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
