# Multi-year loss and capital planning

The capital-planning module connects portfolio run-off, premium income, claims, recoveries,
operating costs and annual capital appropriations in a transparent balance-sheet projection. Its
purpose is to test whether available capacity remains sufficient across a range of internally
consistent scenarios and to pre-agree management responses before a breach occurs.

## Projection mechanics

For each year, the model projects surviving covered exposure from contractual maturity and applies
the selected scenario to expected claims, premium income, delayed recoveries and required capital.
The capital stock reconciles exactly:

`closing capital = opening capital + premium + recoveries + appropriation - claims - operating cost`

Required capital is an illustrative proportion of surviving covered exposure, multiplied by a
scenario-specific prudence factor. Headroom is closing capital less required capital. A negative
value is Red; a positive coverage ratio below 1.25x is Amber.

## Scenario suite

| Scenario | Credit conditions | Capital multiplier |
|---|---|---:|
| Benign | Lower PD and LGD, stronger recoveries | 0.90x |
| Base | Central planning assumptions | 1.00x |
| Downside | PD +50%, LGD +15%, weaker recoveries | 1.25x |
| Severe | PD +125%, LGD +35%, materially weaker recoveries | 1.60x |

The dashboard compares end capital, minimum headroom, minimum coverage, cumulative claims, present
value of surplus and first breach year. It also translates the result into a named action, owner and
timescale.

## Governance and limitations

The scenarios are illustrative and are not probability-weighted forecasts. The framework omits tax,
foreign exchange, inflation, claim volatility around expected values, contingent liabilities,
counterparty failure and fiscal accounting rules. Production use would require approved capital
definitions, finance reconciliation, calibrated dependencies, independent validation, formal
scenario governance and controlled assumption changes.
