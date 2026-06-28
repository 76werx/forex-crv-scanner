"""
ActionForex Pivot Points Parser.

Extrahiert Pivot-Point-Daten aus HTML-Tabellen der Struktur:
  <table class='pivot-main'>
    <tr><th>{TF}</th><th>S3</th><th>S2</th><th>S1</th><th>PP</th><th>R1</th><th>R2</th><th>R3</th></tr>
    <tr><td><a href='...'>PAIR</a></td><td>VAL</td><td>VAL</td><td>VAL</td><td>VAL</td><td>VAL</td><td>VAL</td><td>VAL</td></tr>
  </table>

PP = Pivot Point (Referenzkurs)
S1/S2/S3 = Support-Level (bearish Targets)
R1/R2/R3 = Resistance-Level (bullish Targets)
"""

from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

PAIR_MAP = {
    "eurusd": "EUR/USD", "gbpusd": "GBP/USD", "usdjpy": "USD/JPY",
    "usdchf": "USD/CHF", "audusd": "AUD/USD", "nzdusd": "NZD/USD",
    "usdcad": "USD/CAD", "gbpjpy": "GBP/JPY", "eurjpy": "EUR/JPY",
    "eurgbp": "EUR/GBP", "eurchf": "EUR/CHF", "gbpchf": "GBP/CHF",
}

TF_MAP = {"h": "hourly", "4h": "4h", "d": "daily", "w": "weekly", "m": "monthly"}


def _parse_pivot_table(table) -> list[dict]:
    """Parst eine einzelne Pivot-Tabelle in Dicts."""
    rows = table.find_all("tr")
    if not rows:
        return []

    # Header parsen
    headers = []
    for th in rows[0].find_all("th"):
        headers.append(th.get_text(strip=True).lower())

    if "pp" not in headers or "s1" not in headers:
        return []

    result = []
    for tr in rows[1:]:
        cells = tr.find_all("td")
        if len(cells) < 2:
            continue

        # Pair-Namen aus Link oder Text
        pair_raw = cells[0].get_text(strip=True)
        pair = _normalize_pair(pair_raw)
        if not pair or pair not in PAIR_MAP.values():
            continue

        values = {"pair": pair}
        for i in range(1, min(len(cells), len(headers))):
            label = headers[i]
            try:
                val = float(cells[i].get_text(strip=True))
                values[label] = val
            except ValueError:
                pass

        if "pp" in values:
            result.append(values)

    return result


def _normalize_pair(raw: str) -> str | None:
    """Normalisiert Pair-Namen (EURUSD -> EUR/USD)."""
    raw = raw.strip().upper()
    if "/" in raw:
        return raw
    if len(raw) == 6 and raw[:3] in ["EUR", "GBP", "USD", "AUD", "NZD", "CAD", "CHF", "JPY"]:
        pair = f"{raw[:3]}/{raw[3:]}"
        return pair
    return None


def _infer_bias(pp: float, s1: float, r1: float) -> tuple[str, str, float]:
    """
    Inferiert Direction/Strength aus relativen Abständen.
    Bias in Richtung des engeren Levels (R1 oder S1).
    """
    dist_up = r1 - pp
    dist_down = pp - s1

    if dist_up <= 0 or dist_down <= 0:
        return "neutral", "neutral", 0.50

    ratio = dist_up / dist_down

    if ratio >= 1.05:
        conf = min(0.70, 0.50 + (ratio - 1.0) * 0.25)
        return "long", "buy", round(conf, 2)
    elif ratio <= 0.95:
        conf = min(0.70, 0.50 + (1.0 / ratio - 1.0) * 0.25)
        return "short", "sell", round(conf, 2)
    else:
        return "neutral", "neutral", 0.50


def parse_actionforex(html: str) -> list[SignalRecord]:
    """Hauptfunktion: parst ActionForex Pivot Points in SignalRecords."""
    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table", class_="pivot-main")

    now = datetime.now(timezone.utc).isoformat()
    out: list[SignalRecord] = []

    for table in tables:
        # Timeframe aus erstem Header lesen
        first_th = table.find("th")
        if not first_th:
            continue
        tf_raw = first_th.get_text(strip=True).lower()
        tf = TF_MAP.get(tf_raw, tf_raw)

        rows = _parse_pivot_table(table)

        for row in rows:
            pp = row["pp"]
            s1 = row.get("s1")
            s2 = row.get("s2")
            r1 = row.get("r1")
            r2 = row.get("r2")

            if not all([pp, s1, r1]):
                continue

            direction, strength, confidence = _infer_bias(pp, s1, r1)

            out.append(
                SignalRecord(
                    source="ActionForex",
                    pair=row["pair"],
                    timestamp_utc=now,
                    horizon=tf,
                    timeframe=tf,
                    direction=direction,
                    strength=strength,
                    confidence=confidence,
                    spot=pp,
                    target_low=s1,
                    target_mid=pp,
                    target_high=r1,
                    stop_hint=None,
                    invalidation_text=None,
                    raw_payload={
                        "pp": pp, "s1": s1, "r1": r1,
                        "s2": s2, "r2": r2,
                    },
                )
            )

    return out
