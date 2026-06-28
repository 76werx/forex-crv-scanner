"""
RoboForex Parser – extrahiert strukturierte Trade Ideas mit Entry/Target/Stop.

Trade Ideas Artikel-Struktur pro Pair:
  <h2>GBPUSD trade idea</h2>
  <p>Beschreibung...</p>
  <p>News background...</p>
  <p>(Bild)</p>
  <h3>Trading plan</h3>
  <ul>
    <li>Entry point: 1.3265</li>
    <li>Target 1: 1.3148</li>
    <li>Stop-loss: 1.3306</li>
  </ul>
"""

import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

PAIR_MAP = {
    "xauusd": "XAU/USD", "btcusd": "BTC/USD",
    "eurusd": "EUR/USD", "gbpusd": "GBP/USD", "usdjpy": "USD/JPY",
    "usdchf": "USD/CHF", "audusd": "AUD/USD", "nzdusd": "NZD/USD",
    "usdcad": "USD/CAD", "eurjpy": "EUR/JPY", "eurgbp": "EUR/GBP",
    "gbpjpy": "GBP/JPY", "eurchf": "EUR/CHF", "gbpchf": "GBP/CHF",
}

# Nur unsere getrackten Forex-Pairs
FOREX_PAIRS = {"EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF", "AUD/USD",
               "NZD/USD", "USD/CAD", "EUR/JPY", "EUR/GBP", "GBP/JPY",
               "EUR/CHF", "GBP/CHF"}


def _normalize_price(val: str) -> float | None:
    val = val.strip().replace(",", "")
    try:
        return float(val)
    except ValueError:
        return None


def _infer_direction(text: str) -> tuple[str, str, float]:
    buy_kw = ["buy", "long", "bullish", "purchase", "rise", "upward", "rebound", "growth"]
    sell_kw = ["sell", "short", "bearish", "decline", "fall", "downward", "drop"]
    tl = text.lower()
    bs = sum(1 for k in buy_kw if k in tl)
    ss = sum(1 for k in sell_kw if k in tl)
    if bs > ss:
        return "long", "buy", round(0.55 + min(bs * 0.05, 0.20), 2)
    elif ss > bs:
        return "short", "sell", round(0.55 + min(ss * 0.05, 0.20), 2)
    return "neutral", "neutral", 0.50


def _parse_section(text: str) -> SignalRecord | None:
    """Parst einen Pair-Abschnitt und extrahiert Entry/Target/Stop."""
    # Pair-Namen finden
    pair_match = re.match(r"([A-Z]{6})\s+trade idea", text)
    if not pair_match:
        return None
    pair = PAIR_MAP.get(pair_match.group(1).lower())
    if not pair or pair not in FOREX_PAIRS:
        return None

    # Entry, Target(s), Stop extrahieren
    entry = target = target2 = stop = None

    for line in text.split("\n"):
        line_stripped = line.strip()

        m = re.search(r"Entry\s*point:\s*([\d,]+\.?\d*)", line_stripped, re.IGNORECASE)
        if m:
            entry = _normalize_price(m.group(1))

        m = re.search(r"Target\s*2:\s*([\d,]+\.?\d*)", line_stripped, re.IGNORECASE)
        if m:
            target2 = _normalize_price(m.group(1))

        m = re.search(r"(?:Target\s*1|Target):\s*([\d,]+\.?\d*)", line_stripped, re.IGNORECASE)
        if m and not re.search(r"Target\s*2", line_stripped, re.IGNORECASE):
            target = _normalize_price(m.group(1))

        m = re.search(r"Stop[- ]*loss:\s*([\d,]+\.?\d*)", line_stripped, re.IGNORECASE)
        if m:
            stop = _normalize_price(m.group(1))

    if entry is None or stop is None:
        return None

    direction, strength, confidence = _infer_direction(text)
    crv_target = target or target2 or entry

    now = datetime.now(timezone.utc).isoformat()
    return SignalRecord(
        source="RoboForex",
        pair=pair,
        timestamp_utc=now,
        horizon="intraday",
        timeframe=None,
        direction=direction,
        strength=strength,
        confidence=confidence,
        spot=entry,
        target_low=min(entry, stop) if direction == "long" else min(crv_target, stop),
        target_mid=entry,
        target_high=max(crv_target, stop) if direction == "long" else max(entry, stop),
        stop_hint=stop,
        invalidation_text=None,
        raw_payload={"entry": entry, "target1": target, "target2": target2, "stop": stop},
    )


def parse_roboforex(html: str) -> list[SignalRecord]:
    """Parst Trade Ideas Artikel in SignalRecords."""
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    # Extrahiere den gesamten Text
    full_text = soup.get_text("\n", strip=True)

    # Teile den Text in Abschnitte pro "trade idea" auf
    sections = re.split(r"\n(?=[A-Z]{6}\s+trade idea)", full_text)

    out: list[SignalRecord] = []
    for section in sections:
        if "trade idea" not in section.lower():
            continue
        signal = _parse_section(section.strip())
        if signal:
            out.append(signal)

    return out
