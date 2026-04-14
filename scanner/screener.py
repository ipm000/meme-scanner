"""Token scoring and risk assessment."""


def score_token(pool: dict) -> tuple[int, str]:
    """
    Score a token 0-100. Higher = more interesting.
    Returns (score, label).
    """
    score = 0

    volume_h1 = pool.get("volume_h1", 0) or 0
    volume_h24 = pool.get("volume_h24", 0) or 0
    buys_h1 = pool.get("buys_h1", 0) or 0
    sells_h1 = pool.get("sells_h1", 0) or 0
    buys_h24 = pool.get("buys_h24", 0) or 0
    sells_h24 = pool.get("sells_h24", 0) or 0
    liquidity = pool.get("liquidity_usd", 0) or 0
    price_change_h1 = pool.get("price_change_h1", 0) or 0
    has_socials = bool(pool.get("social_links", ""))

    # === Volume signals (max 30) ===
    if volume_h1 > 100000:
        score += 30
    elif volume_h1 > 50000:
        score += 25
    elif volume_h1 > 10000:
        score += 20
    elif volume_h1 > 5000:
        score += 15
    elif volume_h1 > 1000:
        score += 10
    elif volume_h1 > 100:
        score += 5

    # === Buy pressure (max 25) ===
    total_h1 = buys_h1 + sells_h1
    if total_h1 > 0:
        buy_ratio = buys_h1 / total_h1
        if buy_ratio > 0.8:
            score += 25
        elif buy_ratio > 0.7:
            score += 20
        elif buy_ratio > 0.6:
            score += 15
        elif buy_ratio > 0.5:
            score += 10

    # Transaction count bonus
    if total_h1 > 100:
        score += 5
    elif total_h1 > 50:
        score += 3

    # === Liquidity (max 20) ===
    if liquidity > 50000:
        score += 20
    elif liquidity > 20000:
        score += 15
    elif liquidity > 10000:
        score += 10
    elif liquidity > 5000:
        score += 5
    elif liquidity > 1000:
        score += 2

    # === Price momentum (max 10) ===
    if 10 < price_change_h1 < 500:
        score += 8  # Healthy pump, not too crazy
    elif 5 < price_change_h1 <= 10:
        score += 5
    elif price_change_h1 > 500:
        score += 3  # Too high, might be rug setup

    # === Social presence (max 10) ===
    if has_socials:
        score += 10

    # === Risk flags (deductions) ===
    risk_flags = []
    if liquidity < 1000:
        risk_flags.append("low_liq")
        score -= 15
    if buys_h1 == 0 and sells_h1 > 5:
        risk_flags.append("sell_only")
        score -= 20
    if volume_h1 < 10:
        risk_flags.append("dead")
        score -= 10
    if price_change_h1 > 1000:
        risk_flags.append("pump_dump")
        score -= 10

    score = max(0, min(100, score))

    # Label
    if score >= 70:
        label = "🔥 Hot"
    elif score >= 50:
        label = "👀 Watch"
    elif score >= 30:
        label = "😐 Meh"
    else:
        label = "💀 Skip"

    if risk_flags:
        label += f" [{','.join(risk_flags)}]"

    return score, label


def filter_worthy(pools: list[dict], min_score: int = 30) -> list[dict]:
    """Filter and sort pools by score."""
    scored = []
    for pool in pools:
        s, l = score_token(pool)
        pool["risk_score"] = s
        pool["risk_label"] = l
        if s >= min_score:
            scored.append(pool)
    scored.sort(key=lambda p: p["risk_score"], reverse=True)
    return scored
