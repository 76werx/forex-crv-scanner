def derive_stop_from_spot(direction: str, spot: float, pct: float = 0.005) -> float:
    if direction == "long":
        return spot * (1 - pct)
    if direction == "short":
        return spot * (1 + pct)
    return spot
