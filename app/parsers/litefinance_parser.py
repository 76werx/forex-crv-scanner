"""
LiteFinance Parser – extrahiert Live Forex Rates von litefinance.org.

Die Forex Rates Seite enthält strukturierte HTML-Tabellen:
  Tabelle 0: Major Pairs (AUDUSD, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY)
  Tabelle 1: Cross Rates (EURCHF, EURGBP, EURJPY, GBPCHF, GBPJPY, etc.)
  
Jede Zeile: Symbol | Price | Opening | Max | Min | Change % | Sentiment

Direction aus Change%: positiv → long, negativ → short, nahe 0 → neutral
"""

import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

# Mapping: Symbol-Kürzel -> Pair-Name
SYMBOL_MAP = {
    "AUDUSD": "AUD/USD", "EURUSD": "EUR/USD", "GBPUSD": "GBP/USD",
    "NZDUSD": "NZD/USD", "USDCAD": "USD/CAD", "USDCHF": "USD/CHF",
    "USDJPY": "USD/JPY", "EURCHF": "EUR/CHF", "EURGBP": "EUR/GBP",
    "EURJPY": "EUR/JPY", "GBPCHF": "GBP/CHF", "GBPJPY": "GBP/JPY",
}

# Major Pairs, die wir tracken
TRACKED_SYMBOLS = set(SYMBOL_MAP.keys())

CHANGE_THRESHOLD = 0.5  # % Abweichung für Signal


def _parse_float(val: str) -> float | None:
    """Wandelt String in Float um."""
    val = val.strip().replace(",", "").replace("%", "").replace("N/A", "")
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _infer_direction(change_pct: float | None) -> tuple[str, str, float]:
    """Direction aus Change%. Positiv = long, negativ = short."""
    if change_pct is None:
        return "neutral", "neutral", 0.50

    abs_change = abs(change_pct)
    if abs_change < CHANGE_THRESHOLD:
        return "neutral", "neutral", 0.50

    confidence = min(0.75, 0.50 + abs_change / 10)

    if change_pct > 0:
        return "long", "buy", round(confidence, 2)
    else:
        return "short", "sell", round(confidence, 2)


def _extract_rows(table, expected_symbols: set) -> list[dict]:
    """Extrahiert Datenzeilen aus einer Kurs-Tabelle."""
    rows = table.find_all("tr")
    results = []

    for tr in rows[1:]:  # Header überspringen
        cells = tr.find_all("td")
        if len(cells) < 7:
            continue

        sym = cells[0].get_text(strip=True).upper()
        if sym not in expected_symbols:
            continue

        price = _parse_float(cells[1].get_text(strip=True))
        open_p = _parse_float(cells[2].get_text(strip=True))
        high = _parse_float(cells[3].get_text(strip=True))
        low = _parse_float(cells[4].get_text(strip=True))
        change = _parse_float(cells[6].get_text(strip=True))

        if price is None:
            continue

        results.append({
            "symbol": sym,
            "pair": SYMBOL_MAP[sym],
            "price": price,
            "open": open_p,
            "high": high,
            "low": low,
            "change_pct": change,
        })

    return results


def parse_litefinance(html: str) -> list[SignalRecord]:
    """Parst LiteFinance Forex Rates Seite in SignalRecords."""
    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table")

    now = datetime.now(timezone.utc).isoformat()
    out: list[SignalRecord] = []

    found_pairs = set()

    for table in tables:
        text = table.get_text(" ", strip=True)

        # Tabellen-Typ erkennen: Major (EURUSD+USDJPY) oder Cross (EURCHF+AUDCAD)
        is_major = "EURUSD" in text and "USDJPY" in text and "AUDUSD" in text
        is_cross = "EURCHF" in text and "AUDCAD" in text and "EURGBP" in text

        if not (is_major or is_cross):
            continue

        rows = _extract_rows(table, TRACKED_SYMBOLS)

        for row in rows:
            if row["pair"] in found_pairs:
                continue
            found_pairs.add(row["pair"])
            direction, strength, confidence = _infer_direction(row["change_pct"])

            out.append(
                SignalRecord(
                    source="LiteFinance",
                    pair=row["pair"],
                    timestamp_utc=now,
                    horizon="intraday",
                    timeframe=None,
                    direction=direction,
                    strength=strength,
                    confidence=confidence,
                    spot=row["price"],
                    target_low=None,
                    target_mid=row["price"],
                    target_high=None,
                    stop_hint=None,
                    invalidation_text=None,
                    raw_payload={
                        "price": row["price"],
                        "open": row["open"],
                        "high": row["high"],
                        "low": row["low"],
                        "change_pct": row["change_pct"],
                    },
                )
            )

    return out
