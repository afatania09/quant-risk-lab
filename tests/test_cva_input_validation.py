import pytest

from quant_risk.cva import collateralised_exposure, unilateral_cva


def test_cva_hand_calculation():
    assert unilateral_cva([100, 200], [0.1, 0.2], [1.01, 0.9]) == pytest.approx(16.86)


@pytest.mark.parametrize("ee,pd,df", [
    ([], [], []),
    ([-1], [0.1], [1]),
    ([1], [float("nan")], [1]),
    ([1], [0.1], [0]),
    ([[1]], [[0.1]], [[1]]),
])
def test_invalid_term_structures(ee, pd, df):
    with pytest.raises(ValueError):
        unilateral_cva(ee, pd, df)


def test_invalid_collateral():
    with pytest.raises(ValueError):
        collateralised_exposure([100], minimum_transfer_amount=-1)
