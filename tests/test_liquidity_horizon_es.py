import numpy as np
import pytest

from quant_risk.liquidity_horizon_es import empirical_es, liquidity_horizon_es


def test_fractional_tail():
    assert empirical_es([0,1,2,3],0.625)==pytest.approx((3+0.5*2)/1.5)

def test_ties():
    assert empirical_es([1,2,2,2],0.9)==pytest.approx(2)

@pytest.mark.parametrize("h",[10,20,40,60,120])
def test_single_factor_scaling(h):
    x=np.arange(100,dtype=float)
    total,_=liquidity_horizon_es(x[:,None],[h])
    assert total==pytest.approx(empirical_es(x)*np.sqrt(h/10))

def test_nested_offsets():
    x=np.array([[1,-1],[2,-2],[3,-3]],float)
    total,parts=liquidity_horizon_es(x,[10,20],0.5)
    assert parts[10]==0
    assert total==0

def test_invalid():
    with pytest.raises(ValueError):
        liquidity_horizon_es([[1]],[15])
    with pytest.raises(ValueError):
        empirical_es([np.nan])
