import numpy as np
import pytest

from quant_risk.credit_portfolio import credit_var_es


def test_discrete_credit_tail():
    losses = np.array([0.0] * 99 + [100.0])
    expected, _, es = credit_var_es(losses, confidence=0.975)
    assert expected == pytest.approx(1.0)
    assert es == pytest.approx(40.0)


@pytest.mark.parametrize("losses", [[], [np.nan], [-1], [[1]]])
def test_invalid_credit_losses(losses):
    with pytest.raises(ValueError):
        credit_var_es(losses)
