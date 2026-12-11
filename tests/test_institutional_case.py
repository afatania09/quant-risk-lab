import pytest

from quant_risk.institutional_case import institutional_case


def test_institutional_case():
    result = institutional_case(scenarios=1000)
    assert result == institutional_case(scenarios=1000)
    assert result["portfolio_gbp"] == 500e6
    assert result["stress_ratio"] == pytest.approx(1.8)
    assert result["scenario_loss_gbp"] == pytest.approx(82.5e6)
    assert sum(result["scenario_attribution_gbp"].values()) == result["scenario_loss_gbp"]
    assert result["ten_day_es_975_gbp"] >= result["ten_day_var_975_gbp"]


def test_insufficient_scenarios():
    with pytest.raises(ValueError):
        institutional_case(scenarios=10)
