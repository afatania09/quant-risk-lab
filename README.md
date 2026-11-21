# Quant Risk Lab

[![Tests](https://github.com/afatania09/quant-risk-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/afatania09/quant-risk-lab/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-70e1c1)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-438ca3)](LICENSE)

**A portfolio-grade quantitative risk analytics laboratory spanning market, credit, liquidity, counterparty, concentration, stress-testing and export-credit risk.**

![Export Credit Risk Lab dashboard](assets/export_credit_dashboard_preview.png)

Quant Risk Lab is designed as a reusable Python risk engine rather than a collection of disconnected notebooks. It combines transparent statistical models, portfolio diagnostics, model validation, stress testing and decision-oriented reporting with an interactive export-credit case study.

## Public portfolio context

This repository is the **Python risk and model-governance** component of a wider public portfolio:

- [C++ Quantitative Finance Library](https://github.com/afatania09/cpp-quant-finance-library) — C++20 derivatives pricing, Heston modelling, Monte Carlo, calibration, fixed income and portfolio-risk analytics.
- [UK Property Valuation](https://github.com/afatania09/uk-property-valuation) — transparent Python property-valuation calculations and valuation-method implementations.

The three projects are intentionally complementary: native numerical finance in C++, risk analytics and model validation in Python, and domain-specific valuation software.

> This independent educational project is not affiliated with UK Export Finance.
> It does not reproduce UKEF's proprietary PRISM methodology, use UKEF data or
> implement official OECD premium rules.

## Core quantitative capabilities

| Risk domain | Capability |
|---|---|
| **Market risk** | Historical, delta-normal, Monte Carlo and filtered historical VaR/ES |
| **Risk attribution** | Euler component VaR and volatility risk contributions |
| **Portfolio construction** | Annualised volatility, diversification ratio and effective number of risk bets |
| **Concentration risk** | HHI, effective positions and top-1/top-5 exposure concentration |
| **Drawdown risk** | Maximum drawdown, peak-to-trough duration and recovery diagnostics |
| **Model validation** | Kupiec coverage, Christoffersen independence and conditional-coverage testing |
| **VaR governance** | Indicative Basel 250-day green/yellow/red exception classification |
| **Liquidity risk** | Liquidation horizon, liquidity-adjusted VaR and stressed bid-ask liquidation cost |
| **Credit risk** | PD × LGD × EAD expected loss and structural Merton default probability |
| **Credit portfolio risk** | Rating migration, correlated credit losses and credit VaR/ES |
| **Counterparty risk** | Unilateral CVA, bilateral CVA/DVA and simplified collateral treatment |
| **Stress testing** | Historical and hypothetical factor shocks plus reverse stress testing |
| **IFRS 9** | Stage-sensitive, scenario-weighted 12-month and lifetime ECL |
| **Export credit** | Country limits, underwriting, pricing adequacy, reinsurance and tail-loss analysis |
| **Monthly risk process** | Exact EL movement attribution, multi-year claims and cash-flow projection |
| **Active portfolio management** | Mixed-integer risk-transfer optimisation with country/sector constraints |
| **Operational controls** | Monte Carlo convergence, challenger models and management-information export |
| **Sovereign migration** | Multi-year country-grade paths, stressed transitions and cumulative default loss |
| **Scenario analysis** | Recession, sovereign, commodity and physical-climate portfolio stresses |
| **Parameter risk** | PD/LGD estimation uncertainty and expected-loss confidence intervals |
| **Portfolio planning** | Pipeline approval optimisation under risk-capacity and country-limit constraints |
| **Model assurance** | Automated data controls, model inventory, release gates and reproducible run manifests |
| **Risk appetite** | Portfolio thresholds, breach escalation and transparent deal-level early warnings |
| **Capital planning** | Multi-year claims, reserves, capacity headroom and scenario management actions |

## Why this repo is useful

The project is built around questions a risk analyst, portfolio manager or model reviewer might actually need to answer:

- What are the portfolio's 95% and 99% VaR and Expected Shortfall under competing methodologies?
- Do VaR exceptions occur at the expected rate, and do they cluster?
- Which positions contribute most to volatility and tail risk?
- Is apparent diversification genuine, or is risk concentrated in a few effective bets?
- How concentrated is exposure by name, country, sector or product?
- How severe have historical drawdowns been and how long did recovery take?
- How many days would positions take to liquidate under participation constraints?
- How much does stressed market liquidity add to measured risk?
- What happens to credit losses under correlated defaults and rating migration?
- How large is counterparty valuation adjustment under changing default assumptions?
- Which stresses exhaust risk capacity?
- How do credit, country and product assumptions translate into export-credit pricing and capital decisions?

## Interactive export-credit dashboard

The repository includes a Streamlit application built around a fictional multi-country export-credit portfolio. It converts deal-level assumptions into country-limit monitoring, correlated claims, tail-risk attribution, country-risk screening, IFRS 9 ECL, underwriting, product pricing, reinsurance analysis, reverse stress testing and committee-style reporting.

Install and launch:

```bash
git clone https://github.com/afatania09/quant-risk-lab.git
cd quant-risk-lab
python -m venv .venv
pip install -e ".[dashboard]"
streamlit run dashboard/app.py
```

The dashboard includes seventeen decision views:

1. **Portfolio overview** — exposure, sector mix and deal-level tail contribution.
2. **Risk appetite and watch list** — thresholds, headroom, breaches and deal escalation.
3. **Capital planning** — multi-year losses, capacity headroom and scenario actions.
4. **Country risk monitor** — public macro/governance indicators and early warnings.
5. **Credit underwriting** — corporate scorecard, project-finance overlays, grade and PD.
6. **Product pricer** — amortising exposure, expected loss, capital, premium and RAROC.
7. **Country limits** — utilisation, headroom and traffic-light monitoring.
8. **IFRS 9 ECL** — scenario-weighted 12-month and lifetime expected loss.
9. **Pricing and reinsurance** — portfolio premium adequacy and risk-transfer comparison.
10. **Reverse stress** — PD/LGD sensitivity and capacity breach thresholds.
11. **Monthly operations** — risk movement waterfall and 15-year claims/cash-flow forecast.
12. **Active portfolio management** — constrained reinsurance optimisation and diversification.
13. **Portfolio planning** — future-deal approval under exposure, risk and country constraints.
14. **Sovereign scenarios** — macro-credit stresses, grade migration and parameter uncertainty.
15. **Model validation** — convergence, numerical stability and independent challenger comparison.
16. **Model assurance** — data controls, governed inventory, release gate and run manifest.
17. **Committee report** — narrative reporting and downloadable Excel management information.

Users may upload a compatible CSV; the [data dictionary](docs/data_dictionary.md) defines the required fields.

## Example Python API

```python
import numpy as np
import pandas as pd

from quant_risk import (
    historical_var_es,
    marginal_risk_contribution,
    diversification_ratio,
    concentration_metrics,
    liquidity_adjusted_var,
)

returns = pd.DataFrame(...)
positions = np.array([4_000_000, 3_000_000, 2_000_000])

var_99, es_99 = historical_var_es(returns, positions, confidence=0.99)
contrib = marginal_risk_contribution(returns, positions / positions.sum())
div_ratio = diversification_ratio(returns, positions / positions.sum())
concentration = concentration_metrics(pd.Series(np.abs(positions)))
liquidity_var = liquidity_adjusted_var(var_99, horizon_days=5)
```

## Model governance and validation

The repository intentionally separates model calculation from model governance. Validation tooling now includes unconditional coverage, independence and joint conditional-coverage testing for VaR exceptions, while model documentation records assumptions, use limitations and required controls.

Included documentation:

- [Export-credit model card](docs/export_credit_model_card.md)
- [Country-risk methodology](docs/country_risk_methodology.md)
- [Credit underwriting and pricing methodology](docs/credit_underwriting_and_pricing.md)
- [Monthly portfolio process](docs/monthly_portfolio_process.md)
- [Sovereign migration and scenario methodology](docs/sovereign_scenario_methodology.md)
- [Portfolio planning methodology](docs/portfolio_planning_methodology.md)
- [UKEF role alignment](docs/ukef_role_alignment.md)
- [Data dictionary](docs/data_dictionary.md)
- [General model governance framework](docs/model_governance.md)
- [Model assurance and controlled release](docs/model_assurance_framework.md)
- [Risk appetite and early-warning framework](docs/risk_appetite_framework.md)
- [Multi-year loss and capital planning](docs/capital_planning_methodology.md)
- [Risk interview guide](docs/interview_guide.md)

## Testing

```bash
pip install -e ".[dev]"
pytest
```

Tests cover numerical behaviour, risk decomposition reconciliation, concentration metrics, liquidity calculations, backtesting statistics, export-credit simulations, underwriting and pricing logic.

## Repository structure

```text
src/quant_risk/
  market.py               VaR, ES, filtered historical simulation and component VaR
  portfolio.py            volatility, diversification, drawdown and concentration analytics
  liquidity.py            liquidation horizon and liquidity-adjusted risk
  validation.py           Kupiec and Christoffersen backtesting diagnostics
  credit.py               expected loss and structural default modelling
  credit_portfolio.py     migration and correlated portfolio credit losses
  cva.py                  counterparty valuation adjustment
  stress.py               historical and hypothetical stress testing
  export_credit*.py       export-credit simulation, ECL, pricing and reinsurance
  sovereign_scenarios.py  grade migration, macro-credit scenarios and parameter risk
  portfolio_optimisation.py constrained risk-transfer and challenger-model analytics
  portfolio_planning.py    pipeline evaluation and risk-capacity allocation
  model_assurance.py       data controls, inventory, run manifests and release gates
  risk_appetite.py         portfolio limits, early warnings and escalation reporting
  capital_planning.py      loss scenarios, capital headroom and management actions

dashboard/                interactive decision dashboard
data/                      synthetic portfolio, pipeline and public-context datasets
examples/                  executable case studies
tests/                     numerical and behavioural test suite
docs/                      methodology, governance and model documentation
assets/                    generated visual preview
.github/workflows/         CI tests
```

## Roadmap

Planned extensions include challenger calibration using approved external transition data,
joint multi-period deal optimisation and controlled ingestion of additional public macroeconomic data.

## Disclaimer

This software is provided for education, research and portfolio demonstration. It is not financial, investment, accounting, regulatory, underwriting or professional advice. No liability is accepted for decisions made using it.
