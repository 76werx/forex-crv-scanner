def calc_crv(direction: str, spot: float, target: float, stop: float) -> float:
    if direction == "long":
        reward = target - spot
        risk = spot - stop
    elif direction == "short":
        reward = spot - target
        risk = stop - spot
    else:
        return 0.0

    if reward <= 0 or risk <= 0:
        return 0.0
    return reward / risk
