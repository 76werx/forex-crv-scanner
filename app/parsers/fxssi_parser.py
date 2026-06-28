"""
FXSSI Parser – extrahiert Retail Sentiment (Long/Short Ratio).

Quelle: tradersentiments.com/sentiment/forex
Logik (Contrarian wie FXSSI):
  Long > 60% → short (Masse long, Profis short)
  Short > 60% → long  (Masse short, Profis long)
"""

import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from app.models import SignalRecord

PAIR_MAP = {
    "audjpy": "AUD/JPY", "audusd": "AUD/USD", "euraud": "EUR/AUD",
    "eurchf": "EUR/CHF", "eurgbp": "EUR/GBP", "eurjpy": "EUR/JPY",
    "eurusd": "EUR/USD", "gbpchf": "GBP/CHF", "gbpjpy": "GBP/JPY",
    "gbpusd": "GBP/USD", "nzdusd": "NZD/USD", "usdcad": "USD/CAD",
    "usdchf": "USD/CHF", "usdjpy": "USD/JPY",
}

TRACKED_PAIRS = {
    "EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF", "AUD/USD",
    "NZD/USD", "USD/CAD", "EUR/JPY", "EUR/GBP", "GBP/JPY",
    "EUR/CHF", "GBP/CHF",
}

SENTIMENT_THRESHOLD = 60


def parse_fxssi(html: str) -> list[SignalRecord]:
    """
    Parst Sentiment-Daten mit BeautifulSoup.

    Struktur pro Card:
      <a href="/sentiment/forex/aud-usd">
        <div>Instrument</div>
        <div>AUDUSD</div>
        <span class="...rounded-full...">(Icon)Bearish</span>
        <div>Avg Long</div><div>70%</div>
        <div>Avg Short</div><div>30%</div>
      </a>
    """
    soup = BeautifulSoup(html, "html.parser")
    now = datetime.now(timezone.utc).isoformat()
    out: list[SignalRecord] = []

    # Finde alle Pair-Cards: Links nach /sentiment/forex/
    for link in soup.find_all("a", href=re.compile(r"^/sentiment/forex/")):
        href = link.get("href", "")
        pair_hyphen = href.split("/")[-1]  # z.B. "aud-usd"

        pair_code = pair_hyphen.replace("-", "").lower()
        pair = PAIR_MAP.get(pair_code)
        if not pair or pair not in TRACKED_PAIRS:
            continue

        text = link.get_text(" ", strip=True)

        # Bias aus Span extrahieren
        bias_span = link.find("span", class_=re.compile(r"rounded-full"))
        bias = "neutral"
        if bias_span:
            span_text = bias_span.get_text(" ", strip=True)
            for b in ["Bullish", "Bearish", "Neutral"]:
                if b.lower() in span_text.lower():
                    bias = b.lower()
                    break

        # Long/Short % extrahieren
        long_pct = _extract_pct(text, "Avg Long")
        short_pct = _extract_pct(text, "Avg Short")

        if long_pct is None or short_pct is None:
            continue

        direction, strength, confidence = _calc_contrarian(long_pct, short_pct)

        out.append(
            SignalRecord(
                source="FXSSI",
                pair=pair,
                timestamp_utc=now,
                horizon="intraday",
                timeframe=None,
                direction=direction,
                strength=strength,
                confidence=confidence,
                spot=None,
                target_low=None,
                target_mid=None,
                target_high=None,
                stop_hint=None,
                invalidation_text=None,
                raw_payload={
                    "long_pct": long_pct,
                    "short_pct": short_pct,
                    "bias": bias,
                    "contrarian": direction,
                },
            )
        )

    return out


def _extract_pct(text: str, label: str) -> int | None:
    """Extrahiert Prozentwert nach einem Label."""
    m = re.search(rf'{re.escape(label)}\D*?(\d+)%', text)
    if m:
        return int(m.group(1))
    return None


def _calc_contrarian(long_pct: int, short_pct: int) -> tuple[str, str, float]:
    """Contrarian-Signal aus Long/Short Ratio."""
    if long_pct > SENTIMENT_THRESHOLD:
        conf = min(0.85, 0.50 + (long_pct - 50) / 100)
        return "short", "sell", round(conf, 2)
    elif short_pct > SENTIMENT_THRESHOLD:
        conf = min(0.85, 0.50 + (short_pct - 50) / 100)
        return "long", "buy", round(conf, 2)
    return "neutral", "neutral", 0.50
