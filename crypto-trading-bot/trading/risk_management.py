"""Risk level mapping utilities.

The production bot exposes five discrete risk levels.  Each level maps
onto a :class:`RiskParameters` instance that defines leverage and stop
loss / take profit percentages.  This module provides a lightweight
lookup function that can be reused across the project and easily unit
tested.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class RiskParameters:
    """Simple container for risk parameters."""

    leverage: int
    stop_loss_pct: float  # percentage expressed as e.g. 0.5 for 0.5%
    take_profit_pct: float


RISK_LEVELS: Dict[str, RiskParameters] = {
    "Very Low": RiskParameters(leverage=1, stop_loss_pct=0.5, take_profit_pct=1.0),
    "Low": RiskParameters(leverage=2, stop_loss_pct=1.0, take_profit_pct=2.0),
    "Medium": RiskParameters(leverage=3, stop_loss_pct=1.5, take_profit_pct=3.0),
    "High": RiskParameters(leverage=4, stop_loss_pct=2.0, take_profit_pct=4.0),
    "Very High": RiskParameters(leverage=5, stop_loss_pct=3.0, take_profit_pct=5.0),
}


def get_risk_parameters(level: str) -> RiskParameters:
    """Return :class:`RiskParameters` for the given risk ``level``.

    Parameters
    ----------
    level:
        Name of the risk level, e.g. ``"Low"`` or ``"Very High"``.
    """
    try:
        return RISK_LEVELS[level]
    except KeyError as exc:
        raise ValueError(f"Unknown risk level: {level}") from exc
