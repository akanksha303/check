from src.Backend.agents.state import AgentGraphState


def market_intel_node(state: AgentGraphState) -> AgentGraphState:
    """Analyze point-in-time prices, moving averages, and volatility to classify market regime."""
    trace = list(state.get("agent_trace", []))
    errors = list(state.get("errors", []))
    snapshot = state.get("snapshot")

    if snapshot is None or not snapshot.prices:
        errors.append("MARKET_INTEL_MISSING_SNAPSHOT")
        trace.append("market_intel: failed (missing market snapshot)")
        return {
            **state,
            "market_regime": "unknown",
            "trend_signals": {},
            "agent_trace": trace,
            "errors": errors,
        }

    signals: dict[str, str] = {}
    bullish_count = 0
    total_evaluated = 0

    for ticker, price in sorted(snapshot.prices.items()):
        if price is None or float(price) <= 0.0:
            signals[ticker] = "INVALID_PRICE"
            continue

        s20 = snapshot.sma_20.get(ticker)
        s50 = snapshot.sma_50.get(ticker)
        px = float(price)

        if s20 is not None and s50 is not None:
            sma20_val = float(s20)
            sma50_val = float(s50)
            total_evaluated += 1
            if px > sma20_val and sma20_val >= sma50_val:
                signals[ticker] = "BULLISH"
                bullish_count += 1
            elif px < sma20_val and sma20_val <= sma50_val:
                signals[ticker] = "BEARISH"
            else:
                signals[ticker] = "NEUTRAL"
        else:
            signals[ticker] = "WARMUP"

    if total_evaluated == 0:
        regime = "warmup"
    elif bullish_count / total_evaluated >= 0.60:
        regime = "risk_on"
    elif bullish_count / total_evaluated <= 0.30:
        regime = "risk_off"
    else:
        regime = "mixed"

    trace.append(f"market_intel: regime={regime} ({bullish_count}/{total_evaluated} bullish)")
    return {
        **state,
        "market_regime": regime,
        "trend_signals": signals,
        "agent_trace": trace,
        "errors": errors,
    }