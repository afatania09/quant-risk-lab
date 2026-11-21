import pandas as pd
import pytest

from quant_risk.capital_planning import (
    CapitalPlanAssumptions,
    capital_management_actions,
    capital_planning_report,
    compare_capital_scenarios,
    project_capital_plan,
)


@pytest.fixture
def portfolio():
    return pd.read_csv("data/synthetic_export_credit_portfolio.csv")


def test_base_plan_reconciles_capital_stock(portfolio):
    plan = project_capital_plan(portfolio, "Base")
    assert len(plan) == 10
    assert plan.iloc[0]["opening_capital_gbp_m"] == pytest.approx(650)
    assert plan.iloc[-1]["closing_capital_gbp_m"] == pytest.approx(
        650 + plan["annual_surplus_gbp_m"].sum()
    )
    assert (plan["required_capital_gbp_m"] >= 0).all()


def test_severe_scenario_has_more_claims_than_base(portfolio):
    base = project_capital_plan(portfolio, "Base")
    severe = project_capital_plan(portfolio, "Severe")
    assert severe["expected_claims_gbp_m"].sum() > base["expected_claims_gbp_m"].sum()
    assert severe["required_capital_gbp_m"].sum() > base["required_capital_gbp_m"].sum()


def test_scenario_comparison_is_complete_and_ordered(portfolio):
    result = compare_capital_scenarios(portfolio)
    assert result["scenario"].tolist() == ["Severe", "Downside", "Base", "Benign"]
    assert result["scenario"].is_unique
    assert set(result["status"]) <= {"Green", "Amber", "Red"}


def test_low_opening_capital_triggers_breach_and_action(portfolio):
    assumptions = CapitalPlanAssumptions(
        opening_capital_gbp_m=25,
        annual_appropriation_gbp_m=0,
    )
    comparison = compare_capital_scenarios(portfolio, assumptions)
    actions = capital_management_actions(comparison)
    assert comparison["status"].eq("Red").any()
    assert actions.loc[actions["status"].eq("Red"), "timing"].eq("Immediate").all()


def test_invalid_assumptions_scenario_and_report(portfolio):
    with pytest.raises(ValueError):
        CapitalPlanAssumptions(opening_capital_gbp_m=0)
    with pytest.raises(ValueError):
        project_capital_plan(portfolio, "Unknown")
    assumptions = CapitalPlanAssumptions()
    comparison = compare_capital_scenarios(portfolio, assumptions)
    report = capital_planning_report(
        comparison, capital_management_actions(comparison), assumptions
    )
    assert "Multi-year capital planning report" in report
    assert "Opening capital" in report
