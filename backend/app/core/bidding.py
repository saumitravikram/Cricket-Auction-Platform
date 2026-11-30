"""Bid increment rules. Amounts are in rupees.

Keep in sync with frontend/lib/bidSteps.ts.

An event can define its own brackets: a list of {"from": amount, "step": amount}.
The step for a bid is the step of the highest bracket whose "from" is <= the bid
(bids below the first bracket use the first bracket's step). With no brackets the
built-in default rule applies.
"""
from typing import Optional, Sequence

LAKH = 100_000
CRORE = 100 * LAKH


def _default_step(current_bid: int) -> int:
    """From 10 lakh up: (whole crores + 1) * 10 lakh -> 10L, 20L @1Cr, 30L @2Cr, ...
    Below 10 lakh: the original small tiers."""
    if current_bid >= 10 * LAKH:
        return (current_bid // CRORE + 1) * 10 * LAKH
    if current_bid >= LAKH:
        return 10_000
    if current_bid >= 10_000:
        return 1_000
    if current_bid >= 1_000:
        return 100
    return 50


def min_bid_step(current_bid: int, brackets: Optional[Sequence[dict]] = None) -> int:
    """Bid jump for the current bid, using the event's brackets if it has any."""
    if not brackets:
        return _default_step(current_bid)
    ordered = sorted(brackets, key=lambda b: b["from"])
    step = ordered[0]["step"]
    for b in ordered:
        if current_bid >= b["from"]:
            step = b["step"]
        else:
            break
    return step
