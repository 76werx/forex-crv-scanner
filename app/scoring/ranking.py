from collections import defaultdict
from app.models import RankedPair, SignalRecord
from app.scoring.crv import calc_crv
from app.scoring.stops import derive_stop_from_spot


def direction_vote(records: list[SignalRecord]):
    score = 0.0
    conf_sum = 0.0
    spot = None

    # Bevorzugte Quellen für Spot-Preise (aktuellste zuerst)
    spot_priority = {"Investing": 0, "LiteFinance": 1, "DailyFX": 2, "FXStreet": 3, "ForexCrunch": 4, "WalletInvestor": 5, "RoboForex": 6, "DailyForex": 7, "ActionForex": 8}
    best_spot_source = 999

    for r in records:
        if r.spot is not None:
            source_rank = spot_priority.get(r.source, 99)
            if source_rank < best_spot_source:
                spot = r.spot
                best_spot_source = source_rank
        conf_sum += r.confidence
        if r.direction == "long":
            score += r.confidence
        elif r.direction == "short":
            score -= r.confidence

    if score > 0:
        return "long", abs(score), conf_sum, spot
    if score < 0:
        return "short", abs(score), conf_sum, spot
    return "neutral", 0.0, conf_sum, spot


def rank_pairs(signals: list[SignalRecord]) -> list[RankedPair]:
    grouped: dict[str, list[SignalRecord]] = defaultdict(list)
    for s in signals:
        grouped[s.pair].append(s)

    ranked: list[RankedPair] = []

    for pair, records in grouped.items():
        direction, agreement_raw, conf_sum, spot = direction_vote(records)
        if direction == "neutral" or spot is None:
            continue

        stop = derive_stop_from_spot(direction, spot, pct=0.005)
        target = spot * (1.01 if direction == "long" else 0.99)
        crv = calc_crv(direction, spot, target, stop)

        agreement_score = min(1.0, agreement_raw / max(conf_sum, 1e-9))
        confidence_score = min(1.0, conf_sum / 4.0)
        freshness_score = 1.0

        final_score = (
            0.4 * agreement_score +
            0.35 * min(crv / 3.0, 1.0) +
            0.25 * freshness_score
        )

        ranked.append(
            RankedPair(
                pair=pair,
                direction=direction,
                spot=spot,
                target=target,
                stop=stop,
                reward=abs(target - spot),
                risk=abs(spot - stop),
                crv=crv,
                agreement_score=agreement_score,
                confidence_score=confidence_score,
                freshness_score=freshness_score,
                final_score=final_score,
                sources_used=sorted({r.source for r in records}),
            )
        )

    ranked.sort(key=lambda x: x.final_score, reverse=True)
    return ranked
