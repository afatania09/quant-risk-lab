import numpy as np
import pytest

from quant_risk.validation import christoffersen_independence_test, kupiec_test


@pytest.mark.parametrize("hits", [[0, 0.5], [0, np.nan], [[0, 1]], [0, 2]])
def test_invalid_hits(hits):
    with pytest.raises(ValueError):
        kupiec_test(hits)
    with pytest.raises(ValueError):
        christoffersen_independence_test(hits)


@pytest.mark.parametrize("hit", [0, 1])
def test_constant_hits(hit):
    hits = [hit] * 250
    probability = 0.01 if hit else 0.99
    assert kupiec_test(hits)["statistic"] == pytest.approx(-500 * np.log(probability))
    assert christoffersen_independence_test(hits)["statistic"] == 0
