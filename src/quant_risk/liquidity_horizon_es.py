"""Research-only liquidity horizon ES; not a regulatory capital calculator."""
import numpy as np


def empirical_es(losses, confidence=0.975):
    """Average worst tail mass, including fractional boundary observation."""
    x=np.asarray(losses,dtype=float)
    if x.ndim!=1 or not x.size or not np.all(np.isfinite(x)) or not 0<confidence<1:
        raise ValueError("Require finite loss vector and confidence in (0,1)")
    x=np.sort(x)[::-1]
    mass=(1-confidence)*len(x)
    k=int(np.floor(mass))
    total=x[:k].sum()
    if k<len(x):
        total+=(mass-k)*x[k]
    return float(total/mass)

def liquidity_horizon_es(base_losses, horizons, confidence=0.975):
    """Aggregate nested risk-factor losses over 10-day base scenarios.

    Columns are additive factor losses in common currency; rows are aligned
    10-day scenarios. Uses square-root time scaling and floors component ES
    at zero. Excludes stress scaling, modellability and regulatory constraints.
    """
    x=np.asarray(base_losses,dtype=float)
    h=np.asarray(horizons)
    allowed=np.array([10,20,40,60,120])
    if (x.ndim!=2 or not x.shape[0] or not x.shape[1]
        or h.shape!=(x.shape[1],) or not np.all(np.isin(h,allowed))
        or not np.all(np.isfinite(x))):
        raise ValueError("Require aligned finite losses and valid liquidity horizons")
    components={}
    prev=0
    for horizon in allowed:
        es=max(0.,empirical_es(x[:,h>=horizon].sum(axis=1),confidence))
        components[int(horizon)]=es*np.sqrt((horizon-prev)/10)
        prev=horizon
    return float(np.linalg.norm(list(components.values()))),components


def stress_scaled_es(current_full, current_reduced, stressed_reduced, confidence=0.975):
    """Research proxy: full current ES times floored reduced-set stress ratio.

    Each argument is a (loss matrix, horizons) tuple. Reduced sets must use
    identical horizon assignments; caller is responsible for factor identity.
    """
    if not np.array_equal(current_reduced[1], stressed_reduced[1]):
        raise ValueError("Reduced risk factor horizons must match")
    full = liquidity_horizon_es(*current_full, confidence=confidence)[0]
    reduced = liquidity_horizon_es(*current_reduced, confidence=confidence)[0]
    stressed = liquidity_horizon_es(*stressed_reduced, confidence=confidence)[0]
    if reduced <= 0:
        raise ValueError("Current reduced ES must be positive")
    ratio = max(1.0, stressed / reduced)
    return full * ratio, ratio
