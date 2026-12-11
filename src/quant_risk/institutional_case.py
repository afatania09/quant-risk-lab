"""Synthetic GBP institutional portfolio; no external market data required."""

import numpy as np

from quant_risk.liquidity_horizon_es import empirical_es, stress_scaled_es


def institutional_case(seed: int = 2026, scenarios: int = 10000) -> dict:
    """Return market risk and additive stress attribution in GBP.

    Simulated ten-day factor returns use a shared normal shock and independent
    shocks. Credit spread and rate effects are stylised return proxies.
    This is not a calibrated portfolio or regulatory capital calculation.
    """
    if scenarios < 100:
        raise ValueError("At least 100 scenarios required")
    rng = np.random.default_rng(seed)
    names = ("gilts", "corporate_bonds", "equities", "private_credit")
    positions = np.array([150, 100, 150, 100]) * 1e6
    volatility = np.array([0.015, 0.025, 0.06, 0.035])
    horizons = np.array([10, 40, 20, 120])
    shared = rng.standard_normal((scenarios, 1))
    independent = rng.standard_normal((scenarios, 4))
    losses = -(0.5 * shared + np.sqrt(0.75) * independent) * volatility * positions
    reduced = losses[:, :3]
    scaled, ratio = stress_scaled_es(
        (losses, horizons),
        (reduced, horizons[:3]),
        (1.8 * reduced, horizons[:3]),
    )
    total = losses.sum(axis=1)
    stress = positions * np.array([0.07, 0.12, 0.30, 0.15])
    return {
        "portfolio_gbp": float(positions.sum()),
        "ten_day_var_975_gbp": float(np.quantile(total, 0.975)),
        "ten_day_es_975_gbp": empirical_es(total),
        "stress_scaled_lh_es_gbp": scaled,
        "stress_ratio": ratio,
        "scenario_loss_gbp": float(stress.sum()),
        "scenario_attribution_gbp": dict(zip(names, stress.tolist())),
    }
