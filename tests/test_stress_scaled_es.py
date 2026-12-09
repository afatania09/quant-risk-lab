import numpy as np
import pytest

from quant_risk.liquidity_horizon_es import stress_scaled_es


def test_stress_scaling():
    current = (np.array([[1.0], [2.0]]), [10])
    stressed = (current[0] * 2, [10])
    assert stress_scaled_es(current, current, stressed) == pytest.approx((4, 2))
    assert stress_scaled_es(current, stressed, current) == pytest.approx((2, 1))
    with pytest.raises(ValueError):
        stress_scaled_es(current, (np.zeros((2, 1)), [10]), stressed)
    with pytest.raises(ValueError):
        stress_scaled_es(current, current, (stressed[0], [20]))
