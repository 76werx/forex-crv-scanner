from dataclasses import dataclass, asdict
from typing import Optional, Literal, Any

Direction = Literal["long", "short", "neutral"]
Strength = Literal["strong_sell", "sell", "neutral", "buy", "strong_buy"]


@dataclass
class SignalRecord:
    source: str
    pair: str
    timestamp_utc: str
    horizon: str
    timeframe: Optional[str]
    direction: Direction
    strength: Optional[Strength]
    confidence: float
    spot: Optional[float]
    target_low: Optional[float]
    target_mid: Optional[float]
    target_high: Optional[float]
    stop_hint: Optional[float]
    invalidation_text: Optional[str]
    raw_payload: dict[str, Any]

    def to_dict(self):
        return asdict(self)


@dataclass
class RankedPair:
    pair: str
    direction: Direction
    spot: float
    target: float
    stop: float
    reward: float
    risk: float
    crv: float
    agreement_score: float
    confidence_score: float
    freshness_score: float
    final_score: float
    sources_used: list[str]

    def to_dict(self):
        return asdict(self)
