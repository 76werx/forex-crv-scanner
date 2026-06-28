import re
import io
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

MAP = {
    "Strong Buy": ("long", "strong_buy", 1.00),
    "Buy": ("long", "buy", 0.75),
    "Neutral": ("neutral", "neutral", 0.50),
    "Sell": ("short", "sell", 0.75),
    "Strong Sell": ("short", "strong_sell", 1.00),
}


def parse_pair_and_spot(name_field: str):
    raw = str(name_field).strip()
    # Formate: "EUR/USD 1.1384" oder "EUR/USD1.1384"
    m = re.match(r"^([A-Z]{3}/[A-Z]{3})\s*([0-9.]+)$", raw)
    if m:
        return m.group(1), float(m.group(2))
    # Fallback: nur Pair extrahieren, Rest ignorieren
    m2 = re.match(r"^([A-Z]{3}/[A-Z]{3})", raw)
    if m2:
        return m2.group(1), None
    return raw, None


def parse_investing(html: str) -> list[SignalRecord]:
    soup = BeautifulSoup(html, "html.parser")
    
    # 1. Versuche pd.read_html mit StringIO (robust gegen lxml-File-Issue)
    tables = []
    try:
        tables = pd.read_html(io.StringIO(str(soup)))
    except Exception:
        pass

    if not tables:
        # 2. Fallback: Suche alle <table> Elemente und parse manuell
        tables = _find_tables_manually(soup)

    df = None
    for t in tables:
        cols = [str(c).strip().lower() for c in t.columns]
        col_set = set(cols)
        if "name" in col_set and "type" in col_set:
            df = t
            break

    if df is None:
        return []

    now = datetime.now(timezone.utc).isoformat()
    out: list[SignalRecord] = []

    # Normalisiere Spaltennamen
    df.columns = [str(c).strip().lower() for c in df.columns]

    for _, row in df.iterrows():
        row_type = str(row.get("type", "")).strip()
        if row_type.lower() != "summary:" and row_type.lower() != "summary":
            continue

        pair, spot = parse_pair_and_spot(row.get("name", ""))
        if not pair:
            pair = str(row.get("name", "")).strip()

        for col, tf in [
            ("5 minutes", "5m"),
            ("15 minutes", "15m"),
            ("hourly", "1h"),
            ("daily", "1d"),
        ]:
            if col not in df.columns:
                continue
            raw = str(row[col]).strip()
            direction, strength, conf = MAP.get(raw, ("neutral", "neutral", 0.50))
            out.append(
                SignalRecord(
                    source="Investing",
                    pair=pair,
                    timestamp_utc=now,
                    horizon=tf,
                    timeframe=tf,
                    direction=direction,
                    strength=strength,
                    confidence=conf,
                    spot=spot,
                    target_low=None,
                    target_mid=None,
                    target_high=None,
                    stop_hint=None,
                    invalidation_text=None,
                    raw_payload={"summary": raw},
                )
            )
    return out


def _find_tables_manually(soup) -> list:
    """Fallback: parst HTML-Tabellen manuell in DataFrames."""
    results = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        headers = []
        ths = rows[0].find_all(["th", "td"])
        for th in ths:
            headers.append(th.get_text(strip=True))
        data = []
        for row in rows[1:]:
            cells = row.find_all(["td", "th"])
            vals = [c.get_text(strip=True) for c in cells]
            if vals:
                data.append(vals)
        if headers and data:
            import pandas as pd
            df = pd.DataFrame(data, columns=headers[:len(data[0])])
            results.append(df)
    return results
