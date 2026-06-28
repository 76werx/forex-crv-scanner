"""
FXStreet Parser – extrahiert Forecast-Daten aus Next.js RSC Payloads.

Die Seite nutzt React Server Components mit self.__next_f.push()-Chunks.
Jeder Forecast-Block hat die Struktur:
  ["$","div","PAIR-HORIZON",{"children":[
    [Link zum Pair],
    [Div mit:
      ["Avg.", ..., {"children":"PRICE"}],
      [Proportion-Bar: bullish/bearish/sideways mit width %],
      ["Bias", ..., {"children":"Bullish|Bearish|Sideways"}]
    ]
  ]}]

Spot-Preis: Da die Live-Kurse dynamisch geladen werden, wird der
Weekly-Avg als Spot-Näherung verwendet.
"""

import re
from datetime import datetime, timezone
from app.models import SignalRecord

PAIR_MAP = {
    "eurusd": "EUR/USD", "gbpusd": "GBP/USD", "usdjpy": "USD/JPY",
    "usdchf": "USD/CHF", "audusd": "AUD/USD", "nzdusd": "NZD/USD",
    "usdcad": "USD/CAD", "gbpjpy": "GBP/JPY", "eurjpy": "EUR/JPY",
    "eurgbp": "EUR/GBP",
}

HORIZON_MAP = {"week": "weekly", "month": "monthly", "quarter": "quarterly"}
BIAS_DIRECTION = {"bullish": "long", "bearish": "short", "sideways": "neutral"}
BIAS_STRENGTH = {"bullish": "strong_buy", "bearish": "strong_sell", "sideways": "neutral"}


def _load_rsc_string(html: str) -> str:
    """Extrahiert und kombiniert alle RSC-Chunks zu einem String."""
    chunks = []
    for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html):
        raw = m.group(1)
        try:
            decoded = raw.encode("utf-8").decode("unicode_escape")
        except Exception:
            decoded = raw
        chunks.append(decoded)
    return "".join(chunks)


def _extract_blocks(rsc: str) -> list[dict]:
    """Findet alle PAIR-HORIZON Blöcke im RSC-String."""
    blocks = []
    for m in re.finditer(r'(\$",\"div\",\"([a-z]+)-(week|month|quarter)\",\{)', rsc):
        pair_key = m.group(2)
        horizon_key = m.group(3)
        pair = PAIR_MAP.get(pair_key)
        if not pair:
            continue

        arr_start = rsc.rfind("[", m.start(1) - 200, m.start(1))
        if arr_start < 0:
            continue

        depth = 0
        in_str = False
        esc = False
        block_end = -1
        for i in range(arr_start, len(rsc)):
            ch = rsc[i]
            if esc:
                esc = False
                continue
            if ch == "\\":
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    block_end = i + 1
                    break

        if block_end < 0:
            continue

        blocks.append({
            "pair": pair,
            "pair_key": pair_key,
            "horizon": HORIZON_MAP.get(horizon_key, horizon_key),
            "horizon_key": horizon_key,
            "text": rsc[arr_start:block_end],
        })
    return blocks


def _parse_block(text: str) -> dict | None:
    """Extrahiert Avg-Preis, Bias und Proportionen aus einem Block."""
    avg_m = re.search(
        r'"Avg\..{0,200}?"children"\s*:\s*"([0-9.]+)"', text, re.DOTALL
    )
    if not avg_m:
        return None
    avg_price = float(avg_m.group(1))

    bias = "sideways"
    bias_m = re.search(
        r'"Bias".{0,200}?"children"\s*:\s*"(Bullish|Bearish|Sideways)"',
        text, re.DOTALL | re.IGNORECASE,
    )
    if bias_m:
        bias = bias_m.group(1).lower()

    props = {"bullish": 0.0, "bearish": 0.0, "sideways": 0.0}
    for sentiment in ["bullish", "bearish", "sideways"]:
        wm = re.search(
            rf'"{sentiment}".{{0,200}}?"width"\s*:\s*"([0-9.]+)%"',
            text, re.DOTALL | re.IGNORECASE,
        )
        if wm:
            props[sentiment] = float(wm.group(1))

    # Confidence aus dominantem Proportion-Wert
    dominant = props.get(bias, 0)
    confidence = min(1.0, 0.40 + dominant / 100.0)

    return {
        "avg_price": avg_price,
        "bias": bias,
        "direction": BIAS_DIRECTION.get(bias, "neutral"),
        "strength": BIAS_STRENGTH.get(bias, "neutral"),
        "confidence": confidence,
        "props": props,
    }


def parse_fxstreet(html: str) -> list[SignalRecord]:
    """Hauptfunktion: parst FXStreet Forecast-Seite in SignalRecords."""
    rsc = _load_rsc_string(html)
    if not rsc:
        return []

    blocks = _extract_blocks(rsc)
    if not blocks:
        return []

    now = datetime.now(timezone.utc).isoformat()

    # Spot-Preise aus Weekly-Avg ableiten (je Pair)
    spot_map: dict[str, float] = {}
    for b in blocks:
        if b["horizon_key"] == "week":
            parsed = _parse_block(b["text"])
            if parsed:
                spot_map[b["pair"]] = parsed["avg_price"]

    out: list[SignalRecord] = []
    for block in blocks:
        parsed = _parse_block(block["text"])
        if not parsed:
            continue

        spot = spot_map.get(block["pair"])

        out.append(
            SignalRecord(
                source="FXStreet",
                pair=block["pair"],
                timestamp_utc=now,
                horizon=block["horizon"],
                timeframe=None,
                direction=parsed["direction"],
                strength=parsed["strength"],
                confidence=parsed["confidence"],
                spot=spot,
                target_low=None,
                target_mid=parsed["avg_price"],
                target_high=None,
                stop_hint=None,
                invalidation_text=None,
                raw_payload={
                    "horizon": block["horizon"],
                    "avg_price": parsed["avg_price"],
                    "bias": parsed["bias"],
                    "proportions": parsed["props"],
                },
            )
        )

    return out
