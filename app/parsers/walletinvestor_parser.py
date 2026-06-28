"""
WalletInvestor Parser – extrahiert KI-basierte Forecast-Prognosen.

Tabelle: Rating | Name | FX Rate | 7d Forecast | 3m Forecast | 1y Forecast | 5y Forecast
WalletInvestor listet Pairs teilweise invertiert (USD/GBP statt GBP/USD).
Invertierte Forecasts werden automatisch umgerechnet.
"""

import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

# Mapping: WI-Pair-Name → (unser Pair, invert?)
WI_PAIR_MAP: dict[str, tuple[str, bool]] = {
    "EUR/USD": ("EUR/USD", False),
    "USD/JPY": ("USD/JPY", False),
    "USD/GBP": ("GBP/USD", True),   # invertiert
    "USD/AUD": ("AUD/USD", True),   # invertiert
    "USD/NZD": ("NZD/USD", True),   # invertiert
    "USD/CAD": ("USD/CAD", False),
    "USD/CHF": ("USD/CHF", False),
    "EUR/GBP": ("EUR/GBP", False),
    "EUR/JPY": ("EUR/JPY", False),
    "EUR/CHF": ("EUR/CHF", False),
}

# Pairs die direkt (nicht invertiert) priorisiert werden sollen
DIRECT_PRIORITY = {"EUR/USD"}

TRACKED_OUTPUT = {
    "EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF", "AUD/USD",
    "NZD/USD", "USD/CAD", "EUR/JPY", "EUR/GBP", "GBP/JPY",
    "EUR/CHF", "GBP/CHF",
}

RATING_BOOST = {
    "a+": 0.20, "a": 0.15, "b+": 0.10, "b": 0.05,
    "c+": 0.00, "c": -0.05, "d": -0.10,
}


def _parse_pct(val: str) -> float | None:
    val = val.strip().replace("%", "").replace(",", "").replace("−", "-")
    if not val or val in ("-", "—", "N/A"):
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _calc_direction(forecasts: list, invert: bool = False) -> tuple[str, str, float]:
    weights = [0.40, 0.30, 0.20, 0.10]
    weighted = 0.0
    total_w = 0.0
    for f, w in zip(forecasts, weights):
        if f is not None:
            val = -f if invert else f  # Invertierung
            weighted += val * w
            total_w += w

    if total_w == 0:
        return "neutral", "neutral", 0.50

    avg = weighted / total_w
    abs_avg = abs(avg)
    if abs_avg < 0.5:
        return "neutral", "neutral", 0.50

    conf = round(min(0.80, 0.50 + abs_avg / 20), 2)
    return ("long", "buy", conf) if avg > 0 else ("short", "sell", conf)


def parse_walletinvestor(html: str) -> list[SignalRecord]:
    soup = BeautifulSoup(html, "html.parser")
    now = datetime.now(timezone.utc).isoformat()
    out: list[SignalRecord] = []

    # Mapping: WI-Pair → gesammelte Rohdaten
    raw_data: dict[str, dict] = {}

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue

        headers = [c.get_text(strip=True).lower() for c in rows[0].find_all(["th", "td"])]
        if "rating" not in headers:
            continue

        try:
            i_name = headers.index("name")
            i_price = headers.index("fx rate") if "fx rate" in headers else -1
            i_7d = [i for i, h in enumerate(headers) if "7d" in h][0]
            i_3m = [i for i, h in enumerate(headers) if "3m" in h][0]
            i_1y = [i for i, h in enumerate(headers) if "1y" in h][0]
            i_5y = [i for i, h in enumerate(headers) if "5y" in h][0]
            i_rat = headers.index("rating")
        except (ValueError, IndexError):
            continue

        for tr in rows[1:]:
            cells = tr.find_all("td")
            if len(cells) <= max(i_name, i_price, i_7d, i_3m, i_1y, i_5y):
                continue

            raw_name = cells[i_name].get_text(strip=True)
            m = re.match(r"([A-Z]{3}/[A-Z]{3})", raw_name)
            if not m:
                continue
            wi_pair = m.group(1)

            mapped = WI_PAIR_MAP.get(wi_pair)
            if not mapped:
                # Prüfe auf invertierte Seite: z.B. GBP/USD → USD/GBP
                parts = wi_pair.split("/")
                inv_key = f"{parts[1]}/{parts[0]}"
                mapped = WI_PAIR_MAP.get(inv_key)
                if not mapped:
                    continue
                # Invertierung bleibt gleich (das mapping ist schon korrekt)
                our_pair, invert = mapped
            else:
                our_pair, invert = mapped

            if our_pair not in TRACKED_OUTPUT:
                continue

            price_str = cells[i_price].get_text(strip=True) if i_price >= 0 else ""
            spot = _parse_pct(price_str) if price_str else None
            f7d = _parse_pct(cells[i_7d].get_text(strip=True))
            f3m = _parse_pct(cells[i_3m].get_text(strip=True))
            f1y = _parse_pct(cells[i_1y].get_text(strip=True))
            f5y = _parse_pct(cells[i_5y].get_text(strip=True))
            rating = cells[i_rat].get_text(strip=True).strip() if i_rat < len(cells) else "B"

            # Priorität: direkter Eintrag überschreibt invertierten
            if our_pair in raw_data:
                existing = raw_data[our_pair]
                if existing.get("is_direct") and not existing.get("is_cross"):
                    continue  # Behalte direkten Eintrag
                if not invert and our_pair in DIRECT_PRIORITY:
                    continue  # Behalte direkten EUR/USD

            raw_data[our_pair] = {
                "wi_pair": wi_pair,
                "our_pair": our_pair,
                "invert": invert,
                "spot": spot,
                "f7d": f7d, "f3m": f3m, "f1y": f1y, "f5y": f5y,
                "rating": rating,
                "is_direct": not invert,
                "is_cross": False,
            }

    # Für Pairs ohne direkten Eintrag (GBP/JPY, GBP/CHF) versuche Kreuzkurs
    # über USD/JPY + EUR/GBP bzw. USD/CHF + EUR/GBP
    cross_attempts = [
        ("GBP/JPY", "GBP/USD", "USD/JPY"),   # GBP/JPY ≈ GBP/USD × USD/JPY
        ("GBP/CHF", "GBP/USD", "USD/CHF"),   # GBP/CHF ≈ GBP/USD × USD/CHF
    ]
    for target, base1, base2 in cross_attempts:
        if target in raw_data or target not in TRACKED_OUTPUT:
            continue
        d1 = raw_data.get(base1)
        d2 = raw_data.get(base2)
        if d1 and d2 and d1["f7d"] is not None and d2["f7d"] is not None:
            # Kreuzkurs-Forecast: (1 + a)(1 + b) - 1 ≈ a + b (für kleine %)
            invert_target = d1["invert"]  # Wenn GBP/USD invertiert ist
            raw_data[target] = {
                "wi_pair": f"{base1}+{base2}",
                "our_pair": target,
                "invert": False,
                "spot": None,
                "f7d": round(d1["f7d"] + d2["f7d"], 2),
                "f3m": round(d1["f3m"] + d2["f3m"], 2) if d1["f3m"] is not None and d2["f3m"] is not None else None,
                "f1y": round(d1["f1y"] + d2["f1y"], 2) if d1["f1y"] is not None and d2["f1y"] is not None else None,
                "f5y": round(d1["f5y"] + d2["f5y"], 2) if d1["f5y"] is not None and d2["f5y"] is not None else None,
                "rating": "B",
                "is_direct": False,
                "is_cross": True,
            }

    # SignalRecords erzeugen
    for our_pair, data in raw_data.items():
        if our_pair not in TRACKED_OUTPUT:
            continue

        direction, strength, confidence = _calc_direction(
            [data["f7d"], data["f3m"], data["f1y"], data["f5y"]],
            invert=data["invert"],
        )
        rating_boost = RATING_BOOST.get(data["rating"].lower().strip(), 0.0)
        confidence = round(min(0.85, max(0.50, confidence + rating_boost)), 2)

        out.append(
            SignalRecord(
                source="WalletInvestor",
                pair=our_pair,
                timestamp_utc=now,
                horizon="longterm",
                timeframe=None,
                direction=direction,
                strength=strength,
                confidence=confidence,
                spot=data["spot"],
                target_low=None,
                target_mid=data["spot"],
                target_high=None,
                stop_hint=None,
                invalidation_text=None,
                raw_payload={
                    "wi_pair": data["wi_pair"],
                    "rating": data["rating"],
                    "inverted": data["invert"],
                    "forecast_7d_pct": data["f7d"],
                    "forecast_3m_pct": data["f3m"],
                    "forecast_1y_pct": data["f1y"],
                    "forecast_5y_pct": data["f5y"],
                },
            )
        )

    return out
