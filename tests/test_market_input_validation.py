import numpy as np
import pandas as pd
import pytest

from quant_risk.market import (
    filtered_historical_var_es,
    historical_var_es,
    monte_carlo_var_es,
    parametric_var_es,
)


@pytest.mark.parametrize("method", [
    historical_var_es, parametric_var_es, monte_carlo_var_es, filtered_historical_var_es,
])
def test_invalid_market_inputs(method):
    returns = pd.DataFrame({"asset": [-.01, .02, -.03]})
    with pytest.raises(ValueError):
        method(returns, np.array([100.]), confidence=1.)
    with pytest.raises(ValueError):
        method(returns, np.array([np.inf]))
    with pytest.raises(ValueError):
        method(returns, np.array([[100.]]))


@pytest.mark.parametrize("method", [
    parametric_var_es, monte_carlo_var_es, filtered_historical_var_es,
])
def test_insufficient_sample(method):
    with pytest.raises(ValueError):
        method(pd.DataFrame({"asset": [.01]}), np.array([100.]))
