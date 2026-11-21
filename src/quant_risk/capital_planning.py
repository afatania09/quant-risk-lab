"""Multi-year loss, reserve and risk-capacity planning for export-credit portfolios."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from .portfolio_operations import multi_year_cashflows

CAPITAL_SCENARIOS: dict[str, dict[str, float | str]] = {
    "Benign": {
        "pd_multiplier": 0.75,
        "lgd_multiplier": 0.90,
        "premium_multiplier": 1.02,
        "recovery_multiplier": 1.05,
        "capital_multiplier": 0.90,
        "narrative": "Improving credit quality and recoveries",
    },
    "Base": {
        "pd_multiplier": 1.00,
        "lgd_multiplier": 1.00,
        "premium_multiplier": 1.00,
        "recovery_multiplier": 1.00,
        "capital_multiplier": 1.00,
        "narrative": "Central planning assumptions",
    },
    "Downside": {
        "pd_multiplier": 1.50,
        "lgd_multiplier": 1.15,
        "premium_multiplier": 0.97,
        "recovery_multiplier": 0.85,
        "capital_multiplier": 1.25,
        "narrative": "Broad credit deterioration and weaker recoveries",
    },
    "Severe": {
        "pd_multiplier": 2.25,
        "lgd_multiplier": 1.35,
        "premium_multiplier": 0.90,
        "recovery_multiplier": 0.65,
        "capital_multiplier": 1.60,
        "narrative": "Severe but plausible correlated claims shock",
    },
}


@dataclass(frozen=True)
class CapitalPlanAssumptions:
    """Transparent balance-sheet and capital-planning assumptions."""

    opening_capital_gbp_m: float = 650.0
    annual_appropriation_gbp_m: float = 15.0
    capital_ratio: float = 0.08
    operating_cost_rate: float = 0.002
    discount_rate: float = 0.04
    horizon_years: int = 10

    def __post_init__(self) -> None:
        if self.opening_capital_gbp_m <= 0:
            raise ValueError("opening capital must be positive")
        if self.annual_appropriation_gbp_m < 0:
            raise ValueError("annual appropriation must be non-negative")
        if not 0 < self.capital_ratio < 1 or not 0 <= self.operating_cost_rate < 1:
            raise ValueError("capital and operating-cost rates are invalid")
        if self.discount_rate <= -1 or self.horizon_years < 1:
            raise ValueError("discount rate or planning horizon is invalid")


def project_capital_plan(
    portfolio: pd.DataFrame,
    scenario: str = "Base",
    assumptions: CapitalPlanAssumptions | None = None,
) -> pd.DataFrame:
    """Project claims, income, capital stock and required-capital headroom."""
    if scenario not in CAPITAL_SCENARIOS:
        raise ValueError(f"scenario must be one of {sorted(CAPITAL_SCENARIOS)}")
    assumptions = assumptions or CapitalPlanAssumptions()
    settings = CAPITAL_SCENARIOS[scenario]
    cashflows = multi_year_cashflows(
        portfolio,
        horizon_years=assumptions.horizon_years,
        discount_rate=assumptions.discount_rate,
    )
    projection = cashflows[["year", "surviving_exposure_gbp_m"]].copy()
    projection["scenario"] = scenario
    projection["premium_income_gbp_m"] = (
        cashflows["premium_income_gbp_m"] * float(settings["premium_multiplier"])
    )
    projection["expected_claims_gbp_m"] = (
        cashflows["expected_claims_gbp_m"]
        * float(settings["pd_multiplier"])
        * float(settings["lgd_multiplier"])
    )
    projection["recoveries_gbp_m"] = (
        cashflows["delayed_recoveries_gbp_m"] * float(settings["recovery_multiplier"])
    )
    projection["operating_cost_gbp_m"] = (
        projection["surviving_exposure_gbp_m"] * assumptions.operating_cost_rate
    )
    projection["appropriation_gbp_m"] = assumptions.annual_appropriation_gbp_m
    projection["annual_surplus_gbp_m"] = (
        projection["premium_income_gbp_m"]
        + projection["recoveries_gbp_m"]
        + projection["appropriation_gbp_m"]
        - projection["expected_claims_gbp_m"]
        - projection["operating_cost_gbp_m"]
    )
    projection["opening_capital_gbp_m"] = np.r_[
        assumptions.opening_capital_gbp_m,
        assumptions.opening_capital_gbp_m
        + projection["annual_surplus_gbp_m"].cumsum().to_numpy()[:-1],
    ]
    projection["closing_capital_gbp_m"] = (
        projection["opening_capital_gbp_m"] + projection["annual_surplus_gbp_m"]
    )
    projection["required_capital_gbp_m"] = (
        projection["surviving_exposure_gbp_m"]
        * assumptions.capital_ratio
        * float(settings["capital_multiplier"])
    )
    projection["capital_headroom_gbp_m"] = (
        projection["closing_capital_gbp_m"] - projection["required_capital_gbp_m"]
    )
    projection["capital_coverage_ratio"] = np.where(
        projection["required_capital_gbp_m"] > 0,
        projection["closing_capital_gbp_m"] / projection["required_capital_gbp_m"],
        np.inf,
    )
    projection["status"] = np.select(
        [projection["capital_headroom_gbp_m"] < 0, projection["capital_coverage_ratio"] < 1.25],
        ["Red", "Amber"],
        default="Green",
    )
    discount = 1 / (1 + assumptions.discount_rate) ** projection["year"]
    projection["discounted_surplus_gbp_m"] = projection["annual_surplus_gbp_m"] * discount
    return projection


def compare_capital_scenarios(
    portfolio: pd.DataFrame,
    assumptions: CapitalPlanAssumptions | None = None,
) -> pd.DataFrame:
    """Summarise capital resilience across the full scenario suite."""
    assumptions = assumptions or CapitalPlanAssumptions()
    rows: list[dict[str, Any]] = []
    for scenario, settings in CAPITAL_SCENARIOS.items():
        plan = project_capital_plan(portfolio, scenario, assumptions)
        breached = plan.loc[plan["capital_headroom_gbp_m"].lt(0), "year"]
        rows.append(
            {
                "scenario": scenario,
                "narrative": settings["narrative"],
                "end_capital_gbp_m": float(plan.iloc[-1]["closing_capital_gbp_m"]),
                "minimum_headroom_gbp_m": float(plan["capital_headroom_gbp_m"].min()),
                "minimum_coverage_ratio": float(plan["capital_coverage_ratio"].min()),
                "cumulative_claims_gbp_m": float(plan["expected_claims_gbp_m"].sum()),
                "present_value_surplus_gbp_m": float(plan["discounted_surplus_gbp_m"].sum()),
                "first_breach_year": int(breached.iloc[0]) if not breached.empty else None,
                "status": "Red" if not breached.empty else (
                    "Amber" if plan["status"].eq("Amber").any() else "Green"
                ),
            }
        )
    order = {"Severe": 0, "Downside": 1, "Base": 2, "Benign": 3}
    result = pd.DataFrame(rows)
    result["_order"] = result["scenario"].map(order)
    return result.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def capital_management_actions(comparison: pd.DataFrame) -> pd.DataFrame:
    """Translate scenario results into owned, time-bound management responses."""
    actions: list[dict[str, Any]] = []
    for row in comparison.itertuples():
        if row.status == "Red":
            action = "Prepare capital restoration, reinsurance and origination restriction options"
            owner = "CRO / Finance Director"
            timing = "Immediate"
        elif row.status == "Amber":
            action = "Increase monitoring and pre-position risk-transfer capacity"
            owner = "Portfolio Risk"
            timing = "Within 30 days"
        else:
            action = "Maintain quarterly monitoring and refresh assumptions"
            owner = "Portfolio Analytics"
            timing = "Quarterly"
        actions.append(
            {
                "scenario": row.scenario,
                "status": row.status,
                "trigger": (
                    f"Minimum headroom £{row.minimum_headroom_gbp_m:,.1f}m; "
                    f"coverage {row.minimum_coverage_ratio:.2f}x"
                ),
                "management_action": action,
                "owner": owner,
                "timing": timing,
            }
        )
    return pd.DataFrame(actions)


def capital_planning_report(
    comparison: pd.DataFrame, actions: pd.DataFrame, assumptions: CapitalPlanAssumptions
) -> str:
    """Render a concise committee capital-planning report."""
    scenario_lines = "\n".join(
        f"- **{row.scenario} ({row.status})**: minimum headroom "
        f"£{row.minimum_headroom_gbp_m:,.1f}m, end capital £{row.end_capital_gbp_m:,.1f}m, "
        f"cumulative claims £{row.cumulative_claims_gbp_m:,.1f}m."
        for row in comparison.itertuples()
    )
    action_lines = "\n".join(
        f"- **{row.scenario}:** {row.management_action} — {row.owner}, {row.timing}."
        for row in actions.itertuples()
    )
    return f"""# Multi-year capital planning report

## Planning basis

- Opening capital: £{assumptions.opening_capital_gbp_m:,.1f}m
- Annual appropriation: £{assumptions.annual_appropriation_gbp_m:,.1f}m
- Planning horizon: {assumptions.horizon_years} years
- Base capital ratio: {assumptions.capital_ratio:.1%}

## Scenario results

{scenario_lines}

## Management actions

{action_lines}

These are transparent, illustrative planning scenarios rather than forecasts or official capital
requirements. Production use requires approved methodology, finance reconciliation, independent
validation and documented governance approval.
"""
