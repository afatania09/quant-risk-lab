import numpy as np
import pytest

from quant_risk.credit_portfolio import independent_loss_moments, simulate_credit_losses


def test_exact_two_obligor_distribution():
    pd = np.array([.1, .2])
    lgd = np.array([.5, .5])
    ead = np.array([100., 200.])
    losses = np.array([0., 50., 100., 150.])
    probabilities = np.array([.72, .08, .18, .02])
    mean = np.dot(losses, probabilities)
    variance = np.dot((losses - mean)**2, probabilities)
    assert independent_loss_moments(pd, lgd, ead) == pytest.approx((mean, variance))
    simulated = simulate_credit_losses(pd, lgd, ead, asset_correlation=0.,
                                       simulations=100_000, seed=123)
    assert abs(simulated.mean() - mean) < 5 * np.sqrt(variance / len(simulated))
    assert simulated.var() == pytest.approx(variance, rel=.05)


def test_deterministic_defaults_and_invalid_pd():
    assert independent_loss_moments([0, 1], [.5, .5], [100, 200]) == (100., 0.)
    with pytest.raises(ValueError):
        independent_loss_moments([1.1], [.5], [100])
