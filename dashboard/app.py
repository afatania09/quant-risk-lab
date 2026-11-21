"""Interactive Export Credit Portfolio Risk Dashboard."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from quant_risk.capital_planning import (
    CapitalPlanAssumptions,
    capital_management_actions,
    capital_planning_report,
    compare_capital_scenarios,
    project_capital_plan,
)
from quant_risk.country_risk import assess_country, country_briefing, latest_country_values
from quant_risk.export_credit import (
    concentration_report,
    country_limit_report,
    reverse_stress_lgd_multiplier,
    risk_contributions,
    simulate_export_credit_losses,
    validate_export_portfolio,
)
from quant_risk.export_credit_finance import (
    apply_reinsurance,
    premium_adequacy,
    scenario_weighted_ecl,
)
from quant_risk.model_assurance import (
    assurance_gate,
    assurance_report,
    build_run_manifest,
    data_quality_report,
    model_inventory,
)
from quant_risk.portfolio_operations import (
    create_monthly_snapshot,
    management_workbook,
    monte_carlo_convergence,
    multi_year_cashflows,
    optimise_reinsurance,
    risk_movement_attribution,
)
from quant_risk.portfolio_optimisation import (
    challenger_model_comparison,
    optimise_risk_transfer,
    risk_transfer_concentration,
)
from quant_risk.portfolio_planning import (
    build_approved_portfolio,
    evaluate_new_business_pipeline,
    optimise_new_business_plan,
)
from quant_risk.product_pricing import (
    PRODUCTS,
    price_export_credit,
    product_catalogue,
    shortlist_products,
)
from quant_risk.reporting import executive_risk_report
from quant_risk.risk_appetite import (
    deal_early_warning_register,
    portfolio_risk_appetite,
    risk_appetite_report,
)
from quant_risk.sovereign_scenarios import (
    macro_scenario_comparison,
    migration_projection,
    parameter_uncertainty,
)
from quant_risk.underwriting import assess_corporate_obligor, project_finance_pd

ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO_PATH = ROOT / "data" / "synthetic_export_credit_portfolio.csv"
SCENARIO_PATH = ROOT / "data" / "ifrs9_scenarios.csv"
COUNTRY_RISK_PATH = ROOT / "data" / "country_risk_world_bank.csv"
COVER_POLICY_PATH = ROOT / "data" / "ukef_cover_policy_snapshot.csv"
PIPELINE_PATH = ROOT / "data" / "synthetic_new_business_pipeline.csv"

st.set_page_config(
    page_title="Export Credit Risk Lab",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .stApp {background: #07111f; color: #e8eef6;}
    [data-testid="stSidebar"] {background: #0b1728;}
    .hero {
        padding: 1.35rem 1.5rem; border: 1px solid #203957; border-radius: 18px;
        background: linear-gradient(120deg, #0b1f36 0%, #0b2b31 55%, #17213d 100%);
        margin-bottom: 1rem;
    }
    .eyebrow {color: #70e1c1; font-weight: 700; letter-spacing: .14em; font-size: .75rem;}
    .hero h1 {margin: .25rem 0; color: #f7fbff; font-size: 2.2rem;}
    .hero p {color: #b8c8da; margin: 0; max-width: 850px;}
    [data-testid="stMetric"] {
        background: #0c1a2c; border: 1px solid #1d3551; padding: .8rem;
        border-radius: 14px;
    }
    .decision-card {
        background: #0c1a2c; border-left: 4px solid #70e1c1; padding: 1rem;
        border-radius: 10px; margin: .45rem 0;
    }
    div[data-testid="stDataFrame"] {border: 1px solid #1d3551; border-radius: 12px;}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load_default_data() -> tuple[
    pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    return (
        pd.read_csv(PORTFOLIO_PATH),
        pd.read_csv(SCENARIO_PATH),
        pd.read_csv(COUNTRY_RISK_PATH),
        pd.read_csv(COVER_POLICY_PATH),
        pd.read_csv(PIPELINE_PATH),
    )


default_portfolio, scenarios, country_panel, cover_policy, pipeline = load_default_data()

st.sidebar.markdown("## Portfolio controls")
uploaded = st.sidebar.file_uploader("Upload a compatible portfolio CSV", type="csv")
portfolio = pd.read_csv(uploaded) if uploaded else default_portfolio
confidence = st.sidebar.select_slider(
    "Loss confidence",
    options=[0.95, 0.99, 0.995, 0.999],
    value=0.995,
    format_func=lambda value: f"{value:.1%}",
)
simulations = st.sidebar.select_slider(
    "Monte Carlo scenarios",
    options=[5_000, 10_000, 25_000, 50_000, 100_000],
    value=25_000,
    format_func=lambda value: f"{value:,}",
)
loss_capacity = st.sidebar.number_input(
    "Risk capacity (£m)", min_value=50.0, value=650.0, step=25.0
)
st.sidebar.caption("All example deals are fictional. Countries and sectors are illustrative.")

try:
    clean = validate_export_portfolio(portfolio)
except ValueError as error:
    st.error(f"Portfolio validation failed: {error}")
    st.stop()

simulation = simulate_export_credit_losses(
    clean, simulations=simulations, confidence=confidence
)
countries = concentration_report(clean, "country")
sectors = concentration_report(clean, "sector")
limits = country_limit_report(clean)

st.markdown(
    """
<div class="hero">
  <div class="eyebrow">QUANT RISK LAB · EXPORT CREDIT</div>
  <h1>Portfolio risk, made decision-useful</h1>
  <p>Explore concentrations, correlated claims, country limits, IFRS 9 expected
  credit loss, premium adequacy, reinsurance and reverse stress testing in one
  transparent analytical workflow.</p>
</div>
""",
    unsafe_allow_html=True,
)

metric_columns = st.columns(5)
metric_columns[0].metric("Covered exposure", f"£{clean['covered_ead_gbp_m'].sum():,.0f}m")
metric_columns[1].metric("Expected loss", f"£{simulation.expected_loss:,.1f}m")
metric_columns[2].metric(
    f"{confidence:.1%} loss-at-risk", f"£{simulation.loss_var:,.1f}m"
)
metric_columns[3].metric("Tail expected shortfall", f"£{simulation.expected_shortfall:,.1f}m")
metric_columns[4].metric(
    "Limit watch list", f"{(limits['status'] != 'Green').sum()} countries"
)

(
    overview,
    appetite_tab,
    capital_tab,
    country_tab,
    underwriting_tab,
    pricer_tab,
    limits_tab,
    ifrs_tab,
    pricing_tab,
    stress_tab,
    operations_tab,
    apm_tab,
    planning_tab,
    sovereign_tab,
    validation_tab,
    assurance_tab,
    report_tab,
) = st.tabs(
    [
        "Portfolio overview",
        "Risk appetite & watch list",
        "Capital planning",
        "Country risk monitor",
        "Credit underwriting",
        "Product pricer",
        "Country limits",
        "IFRS 9 ECL",
        "Pricing & reinsurance",
        "Reverse stress",
        "Monthly operations",
        "Active portfolio management",
        "Portfolio planning",
        "Sovereign scenarios",
        "Model validation",
        "Model assurance",
        "Committee report",
    ]
)

plot_template = "plotly_dark"
teal_scale = ["#16344d", "#1e6371", "#35a78a", "#70e1c1"]

with overview:
    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("Country exposure")
        country_fig = px.bar(
            countries.head(12),
            x="exposure_gbp_m",
            y="country",
            orientation="h",
            color="expected_loss_gbp_m",
            color_continuous_scale=teal_scale,
            labels={
                "exposure_gbp_m": "Covered exposure (£m)",
                "expected_loss_gbp_m": "Expected loss (£m)",
                "country": "",
            },
        )
        country_fig.update_layout(
            template=plot_template,
            height=470,
            yaxis={"categoryorder": "total ascending"},
            margin={"l": 10, "r": 20, "t": 15, "b": 10},
        )
        st.plotly_chart(country_fig, width="stretch")
    with right:
        st.subheader("Sector mix")
        sector_fig = px.treemap(
            sectors,
            path=["sector"],
            values="exposure_gbp_m",
            color="expected_loss_gbp_m",
            color_continuous_scale=teal_scale,
            hover_data=["deal_count", "portfolio_share"],
        )
        sector_fig.update_layout(
            template=plot_template, height=470, margin={"t": 15, "b": 10}
        )
        st.plotly_chart(sector_fig, width="stretch")

    contributions = risk_contributions(clean, simulations=min(simulations, 30_000))
    st.subheader("Largest tail-risk contributors")
    contribution_fig = px.bar(
        contributions.head(10),
        x="deal_id",
        y="tail_contribution_gbp_m",
        color="country",
        hover_data=["sector", "covered_ead_gbp_m", "tail_share"],
        labels={"tail_contribution_gbp_m": "Tail contribution (£m)", "deal_id": "Deal"},
    )
    contribution_fig.update_layout(
        template=plot_template,
        height=390,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
    )
    st.plotly_chart(contribution_fig, width="stretch")

with appetite_tab:
    st.subheader("Portfolio risk appetite and early-warning register")
    appetite = portfolio_risk_appetite(
        portfolio,
        loss_var_gbp_m=simulation.loss_var,
        expected_shortfall_gbp_m=simulation.expected_shortfall,
        loss_capacity_gbp_m=loss_capacity,
    )
    watchlist = deal_early_warning_register(portfolio)
    appetite_report = risk_appetite_report(appetite, watchlist)
    appetite_counts = appetite["status"].value_counts()
    watch_counts = watchlist["status"].value_counts()
    overall_appetite = (
        "Red" if appetite_counts.get("Red", 0) else
        "Amber" if appetite_counts.get("Amber", 0) else "Green"
    )
    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Overall appetite", overall_appetite)
    r2.metric("Red portfolio measures", int(appetite_counts.get("Red", 0)))
    r3.metric("Red deal warnings", int(watch_counts.get("Red", 0)))
    r4.metric("Amber deal warnings", int(watch_counts.get("Amber", 0)))
    appetite_chart = px.bar(
        appetite,
        x="metric",
        y="value",
        color="status",
        color_discrete_map={"Green": "#70e1c1", "Amber": "#ffb86b", "Red": "#ff6b6b"},
        labels={"metric": "", "value": "Observed ratio", "status": "Status"},
    )
    appetite_chart.update_layout(
        template=plot_template,
        height=430,
        xaxis_tickangle=-25,
        yaxis_tickformat=".0%",
    )
    st.plotly_chart(appetite_chart, width="stretch")
    st.dataframe(
        appetite.style.format({"value": "{:.2%}", "red_headroom": "{:+.2%}"}),
        width="stretch",
        hide_index=True,
    )
    st.markdown("#### Deal early-warning register")
    warning_filter = st.segmented_control(
        "Watch-list filter", ["Red and Amber", "Red", "All"], default="Red and Amber"
    )
    if warning_filter == "Red":
        displayed_watchlist = watchlist.loc[watchlist["status"].eq("Red")]
    elif warning_filter == "All":
        displayed_watchlist = watchlist
    else:
        displayed_watchlist = watchlist.loc[watchlist["status"].isin(["Red", "Amber"])]
    st.dataframe(
        displayed_watchlist.style.format(
            {
                "covered_ead_gbp_m": "£{:,.1f}m",
                "pd": "{:.2%}",
                "country_utilisation": "{:.1%}",
                "pricing_cover": "{:.2f}x",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        "Download risk-appetite exception report",
        data=appetite_report,
        file_name="portfolio_risk_appetite_report.md",
        mime="text/markdown",
        width="stretch",
    )
    st.caption(
        "Thresholds are transparent illustrative settings, not official UKEF risk appetite. "
        "Red cases require documented review; Amber cases remain under monthly monitoring."
    )

with capital_tab:
    st.subheader("Multi-year loss and capital planning")
    cap_1, cap_2, cap_3 = st.columns(3)
    annual_appropriation = cap_1.number_input(
        "Annual capital appropriation (£m)", min_value=0.0, value=15.0, step=5.0
    )
    capital_ratio = cap_2.number_input(
        "Base required-capital ratio", min_value=0.01, max_value=0.50,
        value=0.08, step=0.01, format="%.2f"
    )
    planning_horizon = cap_3.select_slider(
        "Planning horizon", options=[5, 7, 10, 12, 15], value=10,
        format_func=lambda value: f"{value} years"
    )
    capital_assumptions = CapitalPlanAssumptions(
        opening_capital_gbp_m=loss_capacity,
        annual_appropriation_gbp_m=annual_appropriation,
        capital_ratio=capital_ratio,
        horizon_years=planning_horizon,
    )
    capital_comparison = compare_capital_scenarios(portfolio, capital_assumptions)
    capital_actions = capital_management_actions(capital_comparison)
    selected_capital_scenario = st.segmented_control(
        "Projection scenario",
        ["Benign", "Base", "Downside", "Severe"],
        default="Base",
    )
    selected_capital_plan = project_capital_plan(
        portfolio, selected_capital_scenario, capital_assumptions
    )
    selected_summary = capital_comparison.loc[
        capital_comparison["scenario"].eq(selected_capital_scenario)
    ].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Scenario status", selected_summary["status"])
    c2.metric("Minimum headroom", f"£{selected_summary['minimum_headroom_gbp_m']:,.1f}m")
    c3.metric("End capital", f"£{selected_summary['end_capital_gbp_m']:,.1f}m")
    c4.metric("Cumulative claims", f"£{selected_summary['cumulative_claims_gbp_m']:,.1f}m")

    capital_fig = go.Figure()
    capital_fig.add_trace(
        go.Scatter(
            x=selected_capital_plan["year"],
            y=selected_capital_plan["closing_capital_gbp_m"],
            name="Closing capital",
            mode="lines+markers",
            line={"color": "#70e1c1", "width": 3},
        )
    )
    capital_fig.add_trace(
        go.Scatter(
            x=selected_capital_plan["year"],
            y=selected_capital_plan["required_capital_gbp_m"],
            name="Required capital",
            mode="lines+markers",
            line={"color": "#ffb86b", "width": 3},
        )
    )
    capital_fig.update_layout(
        template=plot_template,
        height=430,
        xaxis_title="Planning year",
        yaxis_title="Capital (£m)",
        hovermode="x unified",
    )
    st.plotly_chart(capital_fig, width="stretch")

    st.markdown("#### Scenario resilience comparison")
    st.dataframe(
        capital_comparison.style.format(
            {
                "end_capital_gbp_m": "£{:,.1f}m",
                "minimum_headroom_gbp_m": "£{:,.1f}m",
                "minimum_coverage_ratio": "{:.2f}x",
                "cumulative_claims_gbp_m": "£{:,.1f}m",
                "present_value_surplus_gbp_m": "£{:,.1f}m",
            },
            na_rep="No breach",
        ),
        width="stretch",
        hide_index=True,
    )
    st.markdown("#### Pre-agreed management actions")
    st.dataframe(capital_actions, width="stretch", hide_index=True)
    capital_report = capital_planning_report(
        capital_comparison, capital_actions, capital_assumptions
    )
    st.download_button(
        "Download capital planning report",
        data=capital_report,
        file_name="multi_year_capital_planning_report.md",
        mime="text/markdown",
        width="stretch",
    )
    st.caption(
        "The balance-sheet projection is an illustrative management-planning tool, not an "
        "official capital requirement, fiscal forecast or UKEF methodology."
    )

with country_tab:
    st.subheader("Country risk and exposure monitor")
    st.caption(
        "Independent screening score using public World Bank macroeconomic and governance "
        "indicators, combined with fictional portfolio exposure and a dated snapshot of "
        "public UKEF cover indications. This is not an official UKEF or OECD risk score."
    )
    available_countries = sorted(set(clean["country"]) & set(country_panel["country"]))
    portfolio_screen = []
    for country in available_countries:
        country_values, _ = latest_country_values(country_panel, country)
        country_assessment = assess_country(country_values)
        country_limit = limits.loc[limits["country"] == country].iloc[0]
        portfolio_screen.append(
            {
                "country": country,
                "risk_score": country_assessment.score,
                "grade": country_assessment.grade,
                "exposure_gbp_m": country_limit["exposure_gbp_m"],
                "utilisation": country_limit["utilisation"],
                "warnings": len(country_assessment.warnings),
                "data_coverage": country_assessment.coverage,
            }
        )
    screen = pd.DataFrame(portfolio_screen)
    screen_fig = px.scatter(
        screen,
        x="risk_score",
        y="utilisation",
        size="exposure_gbp_m",
        color="warnings",
        hover_name="country",
        hover_data={"grade": True, "data_coverage": ":.0%", "exposure_gbp_m": ":.1f"},
        color_continuous_scale=teal_scale,
        labels={
            "risk_score": "Independent country-risk score",
            "utilisation": "Illustrative country-limit utilisation",
            "warnings": "Warnings",
        },
    )
    screen_fig.add_vline(x=60, line_dash="dash", line_color="#ff788c")
    screen_fig.add_hline(y=0.8, line_dash="dash", line_color="#d8aa45")
    screen_fig.update_yaxes(tickformat=".0%")
    screen_fig.update_layout(template=plot_template, height=430, margin={"t": 25})
    st.plotly_chart(screen_fig, width="stretch")

    selected_country = st.selectbox("Country profile", available_countries)
    values, vintage = latest_country_values(country_panel, selected_country)
    assessment = assess_country(values)
    selected_limit = limits.loc[limits["country"] == selected_country].iloc[0]
    policy = cover_policy.loc[cover_policy["country"] == selected_country].iloc[0]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Independent risk score", f"{assessment.score:.1f} / 100")
    c2.metric("Screening grade", assessment.grade)
    c3.metric("Covered exposure", f"£{selected_limit['exposure_gbp_m']:,.0f}m")
    c4.metric("Limit utilisation", f"{selected_limit['utilisation']:.1%}")
    c5.metric("UKEF appetite snapshot", policy["market_risk_appetite"])

    left, right = st.columns([1.1, 1])
    with left:
        display_components = assessment.components.assign(
            indicator=lambda frame: frame["indicator"].str.replace("_", " ").str.title()
        ).sort_values("risk_score")
        component_fig = px.bar(
            display_components,
            x="risk_score",
            y="indicator",
            orientation="h",
            color="risk_score",
            color_continuous_scale=["#70e1c1", "#d8aa45", "#ff788c"],
            range_color=[0, 100],
            hover_data={"value": ":.2f", "effective_weight": ":.1%"},
            labels={"risk_score": "Component risk (0–100)", "indicator": ""},
        )
        component_fig.update_layout(template=plot_template, height=430, margin={"t": 20})
        st.plotly_chart(component_fig, width="stretch")
    with right:
        st.markdown("#### Public cover-policy context")
        st.markdown(
            f'<div class="decision-card"><b>Cash / short term:</b> '
            f'{policy["short_term_cover"]}<br><b>Medium / long term:</b> '
            f'{policy["medium_long_term_cover"]}<br><b>Care on location:</b> '
            f'{"Yes" if policy["care_on_location"] else "No"}<br>'
            f'<b>Sustainable lending criteria:</b> '
            f'{"Yes" if policy["sustainable_lending"] else "No"}</div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Snapshot: {policy['snapshot_date']}. Policy can change at any time.")
        st.link_button("Check current UKEF policy", policy["source_url"], width="stretch")
        st.markdown("#### Early-warning signals")
        if assessment.warnings:
            for warning in assessment.warnings:
                st.warning(warning)
        else:
            st.success("No severe model threshold triggered in the latest available readings.")

    history = country_panel.loc[country_panel["country"] == selected_country].copy()
    history = history.loc[history["indicator"].isin(["gdp_growth", "inflation", "current_account"])]
    history["indicator"] = history["indicator"].str.replace("_", " ").str.title()
    trend_fig = px.line(
        history,
        x="year",
        y="value",
        color="indicator",
        markers=True,
        labels={"value": "Indicator value (%)", "year": "", "indicator": ""},
    )
    trend_fig.update_layout(template=plot_template, height=360, margin={"t": 25})
    st.plotly_chart(trend_fig, width="stretch")

    brief = country_briefing(
        selected_country,
        assessment,
        selected_limit["exposure_gbp_m"],
        selected_limit["utilisation"],
        vintage,
        f"The public UKEF market-risk-appetite snapshot is {policy['market_risk_appetite']}",
    )
    st.download_button(
        "Download country briefing",
        data=brief,
        file_name=f"{selected_country.lower().replace(' ', '_')}_country_brief.md",
        mime="text/markdown",
        width="stretch",
    )

with underwriting_tab:
    st.subheader("Corporate and project credit underwriting")
    st.caption(
        "A transparent financial-ratio scorecard converts obligor fundamentals and the "
        "country overlay into an indicative grade and annual PD. Inputs are illustrative."
    )
    u1, u2, u3, u4 = st.columns(4)
    debt_ebitda = u1.number_input("Debt / EBITDA", 0.0, 15.0, 3.0, 0.25)
    interest_cover = u2.number_input("EBITDA / interest", 0.1, 20.0, 4.0, 0.25)
    dscr = u3.number_input("Debt-service coverage", 0.1, 5.0, 1.4, 0.05)
    current_ratio = u4.number_input("Current ratio", 0.1, 5.0, 1.3, 0.1)
    u5, u6, u7, u8 = st.columns(4)
    operating_margin = u5.number_input("Operating margin", -0.5, 0.6, 0.12, 0.01, format="%.2f")
    revenue_growth = u6.number_input("Revenue growth", -0.5, 0.8, 0.05, 0.01, format="%.2f")
    underwriting_country = u7.selectbox("Country overlay", available_countries, key="uw_country")
    years_trading = u8.number_input("Years trading", 1, 100, 10)
    uw_values, _ = latest_country_values(country_panel, underwriting_country)
    uw_country_score = assess_country(uw_values).score
    credit = assess_corporate_obligor(
        debt_to_ebitda=debt_ebitda,
        interest_coverage=interest_cover,
        debt_service_coverage=dscr,
        current_ratio=current_ratio,
        operating_margin=operating_margin,
        revenue_growth=revenue_growth,
        country_risk_score=uw_country_score,
        years_trading=years_trading,
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Obligor score", f"{credit.score:.1f} / 100")
    m2.metric("Indicative grade", credit.grade)
    m3.metric("Base annual PD", f"{credit.one_year_pd:.2%}")
    m4.metric("Country overlay", f"{uw_country_score:.1f} / 100")

    project_toggle = st.toggle("Apply project-finance overlays")
    pricing_pd = credit.one_year_pd
    if project_toggle:
        p1, p2 = st.columns(2)
        completion = p1.select_slider("Completion risk", ["Low", "Medium", "High"], value="Medium")
        offtake = p2.select_slider("Offtake strength", ["Strong", "Adequate", "Weak"], value="Adequate")
        pricing_pd = project_finance_pd(credit.one_year_pd, dscr, completion, offtake)
        st.metric("PD after project overlays", f"{pricing_pd:.2%}")
    credit_fig = px.bar(
        credit.components.sort_values("contribution"), x="contribution", y="component",
        orientation="h", color="risk_score", color_continuous_scale=teal_scale,
        hover_data={"raw_value": ":.2f", "weight": ":.0%", "risk_score": ":.1f"},
        labels={"contribution": "Weighted score contribution", "component": ""},
    )
    credit_fig.update_layout(template=plot_template, height=420, margin={"t": 20})
    st.plotly_chart(credit_fig, width="stretch")
    if credit.flags:
        st.markdown("#### Underwriting flags")
        for flag in credit.flags:
            st.warning(flag)

with pricer_tab:
    st.subheader("Export-credit product selector and economic pricer")
    st.caption(
        "Prices an amortising covered exposure from expected loss, economic capital and "
        "operating cost. It is an independent demonstration—not UKEF's internal model."
    )
    s1, s2, s3 = st.columns([1.5, 1, 1])
    deal_need = s1.selectbox(
        "What does the transaction need?",
        [
            "Finance an overseas buyer", "Protect exporter from non-payment",
            "Provide exporter working capital", "Support a contract bond",
        ],
    )
    selection_amount = s2.number_input("Selection amount (£m)", 1.0, 2_000.0, 100.0)
    selection_tenor = s3.number_input("Selection term (years)", 0.5, 30.0, 5.0, 0.5)
    shortlist = shortlist_products(deal_need, selection_amount, selection_tenor)
    st.dataframe(
        shortlist.style.format({"fit_score": "{:.0f} / 100"}),
        hide_index=True, width="stretch",
    )
    selected_product = st.selectbox(
        "Product to price", list(PRODUCTS),
        index=list(PRODUCTS).index(shortlist.iloc[0]["product"]), key="pricing_product",
    )
    details = PRODUCTS[selected_product]
    st.markdown(
        f'<div class="decision-card"><b>{selected_product}</b><br>{details["purpose"]}<br>'
        f'<b>Risk entity:</b> {details["risk_entity"]} · <b>Charge:</b> '
        f'{details["pricing_basis"]}</div>', unsafe_allow_html=True,
    )
    d1, d2, d3, d4 = st.columns(4)
    deal_amount = d1.number_input("Facility / contract amount (£m)", 1.0, 2_000.0, 100.0, 5.0)
    deal_pd = d2.number_input("Annual PD", 0.0001, 0.50, 0.02, 0.0025, format="%.4f")
    deal_lgd = d3.number_input("LGD", 0.0, 1.0, 0.50, 0.05)
    cover_share = d4.number_input(
        "Covered share", 0.0, 1.0, float(details["typical_cover"]), 0.05
    )
    d5, d6, d7, d8 = st.columns(4)
    tenor = d5.number_input("Total tenor (years)", 1.0, 30.0, 8.0, 0.5)
    drawdown = d6.number_input("Drawdown period (years)", 0.0, 10.0, 1.0, 0.5)
    profile = d7.selectbox("Repayment profile", ["Equal principal", "Bullet"])
    external_floor = d8.number_input(
        "External MPR floor (upfront)", 0.0, 1.0, 0.0, 0.005, format="%.3f",
        help="Optional user-supplied floor. The app does not calculate the official OECD MPR.",
    )
    priced = price_export_credit(
        product=selected_product, amount_gbp_m=deal_amount, annual_pd=deal_pd,
        lgd=deal_lgd, tenor_years=tenor, guarantee_share=cover_share,
        drawdown_years=drawdown, repayment_profile=profile,
        oecd_mpr_floor_rate=external_floor,
    )
    q1, q2, q3, q4, q5 = st.columns(5)
    q1.metric("Covered exposure", f"£{priced.exposure_gbp_m:,.1f}m")
    q2.metric("Lifetime expected loss", f"£{priced.expected_loss_gbp_m:,.2f}m")
    q3.metric("Economic capital", f"£{priced.economic_capital_gbp_m:,.2f}m")
    q4.metric("Required premium", f"£{priced.required_premium_gbp_m:,.2f}m")
    q5.metric("Quoted upfront rate", f"{priced.quoted_upfront_rate:.2%}")
    st.markdown(
        f'<div class="decision-card"><b>Equivalent annual spread:</b> '
        f'{priced.equivalent_annual_spread_bps:,.0f} bps · <b>Illustrative RAROC:</b> '
        f'{priced.risk_adjusted_return:.1%} · <b>Binding basis:</b> '
        f'{"external floor" if priced.floor_upfront_rate > priced.model_upfront_rate else "economic model"}'
        f'</div>', unsafe_allow_html=True,
    )
    exposure_fig = px.area(
        priced.schedule, x="year", y="opening_exposure_gbp_m",
        labels={"year": "Year", "opening_exposure_gbp_m": "Outstanding exposure (£m)"},
    )
    exposure_fig.update_traces(line_color="#70e1c1", fillcolor="rgba(112,225,193,.22)")
    exposure_fig.update_layout(template=plot_template, height=350, margin={"t": 20})
    st.plotly_chart(exposure_fig, width="stretch")
    st.markdown("#### PD × LGD premium sensitivity")
    sensitivity = []
    for pd_multiplier in [0.5, 1.0, 1.5, 2.0]:
        for lgd_multiplier in [0.75, 1.0, 1.25, 1.5]:
            stressed_price = price_export_credit(
                product=selected_product, amount_gbp_m=deal_amount,
                annual_pd=min(deal_pd * pd_multiplier, 0.999),
                lgd=min(deal_lgd * lgd_multiplier, 1.0), tenor_years=tenor,
                guarantee_share=cover_share, drawdown_years=drawdown,
                repayment_profile=profile, oecd_mpr_floor_rate=external_floor,
            )
            sensitivity.append(
                {"PD multiplier": pd_multiplier, "LGD multiplier": lgd_multiplier,
                 "Required premium rate": stressed_price.model_upfront_rate}
            )
    sensitivity_table = pd.DataFrame(sensitivity).pivot(
        index="LGD multiplier", columns="PD multiplier", values="Required premium rate"
    )
    sensitivity_fig = px.imshow(
        sensitivity_table, text_auto=".1%", color_continuous_scale=teal_scale,
        labels={"x": "PD multiplier", "y": "LGD multiplier", "color": "Model rate"},
    )
    sensitivity_fig.update_layout(template=plot_template, height=380)
    st.plotly_chart(sensitivity_fig, width="stretch")
    with st.expander("Compare supported product structures"):
        st.dataframe(product_catalogue(), hide_index=True, width="stretch")
    st.download_button(
        "Download pricing cash flows", priced.schedule.to_csv(index=False),
        "illustrative_export_credit_price.csv", "text/csv", width="stretch",
    )

with limits_tab:
    st.subheader("Country exposure limit monitor")
    status_order = {"Red": 0, "Amber": 1, "Green": 2}
    displayed_limits = limits.assign(
        _status_order=limits["status"].map(status_order)
    ).sort_values(["_status_order", "utilisation"], ascending=[True, False])
    st.dataframe(
        displayed_limits.drop(columns="_status_order").style.format(
            {
                "exposure_gbp_m": "£{:,.1f}m",
                "limit_gbp_m": "£{:,.1f}m",
                "expected_loss_gbp_m": "£{:,.2f}m",
                "utilisation": "{:.1%}",
                "headroom_gbp_m": "£{:,.1f}m",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    gauge_country = st.selectbox("Inspect country", limits["country"].tolist())
    selected = limits.loc[limits["country"] == gauge_country].iloc[0]
    gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=selected["utilisation"] * 100,
            number={"suffix": "%"},
            title={"text": f"{gauge_country} limit utilisation"},
            gauge={
                "axis": {"range": [0, max(120, selected["utilisation"] * 110)]},
                "bar": {"color": "#70e1c1"},
                "steps": [
                    {"range": [0, 80], "color": "#123249"},
                    {"range": [80, 100], "color": "#6d5a26"},
                    {"range": [100, 120], "color": "#6b2935"},
                ],
                "threshold": {"line": {"color": "#ff788c", "width": 4}, "value": 100},
            },
        )
    )
    gauge.update_layout(
        template=plot_template, height=330, margin={"t": 60, "b": 20}
    )
    st.plotly_chart(gauge, width="stretch")

with ifrs_tab:
    ecl = scenario_weighted_ecl(clean, scenarios)
    total_ecl = ecl["scenario_weighted_ecl_gbp_m"].sum()
    stage_summary = (
        ecl.groupby("ifrs9_stage", as_index=False)["scenario_weighted_ecl_gbp_m"].sum()
    )
    a, b = st.columns(2)
    a.metric("Scenario-weighted ECL", f"£{total_ecl:,.1f}m")
    b.metric("Stage 2/3 share", f"{ecl.loc[ecl['ifrs9_stage'] > 1, 'scenario_weighted_ecl_gbp_m'].sum() / total_ecl:.1%}")
    stage_fig = px.bar(
        stage_summary,
        x="ifrs9_stage",
        y="scenario_weighted_ecl_gbp_m",
        labels={
            "ifrs9_stage": "IFRS 9 stage",
            "scenario_weighted_ecl_gbp_m": "Scenario-weighted ECL (£m)",
        },
        text_auto=".2s",
    )
    stage_fig.update_layout(template=plot_template, height=360)
    st.plotly_chart(stage_fig, width="stretch")
    with st.expander("Macroeconomic scenario assumptions"):
        st.dataframe(
            scenarios.style.format(
                {"weight": "{:.0%}", "pd_multiplier": "{:.2f}×", "lgd_multiplier": "{:.2f}×"}
            ),
            hide_index=True,
            width="stretch",
        )

with pricing_tab:
    pricing = premium_adequacy(clean)
    inadequate = pricing["adequacy_ratio"] < 1
    p1, p2, p3 = st.columns(3)
    p1.metric("Annual premium", f"£{pricing['annual_premium_gbp_m'].sum():,.1f}m")
    p2.metric("Required premium", f"£{pricing['required_premium_gbp_m'].sum():,.1f}m")
    p3.metric("Deals below adequacy", f"{inadequate.sum()} / {len(pricing)}")
    pricing_fig = px.scatter(
        pricing,
        x="required_premium_gbp_m",
        y="annual_premium_gbp_m",
        size="covered_ead_gbp_m",
        color="country",
        hover_name="deal_id",
        labels={
            "required_premium_gbp_m": "Illustrative required premium (£m)",
            "annual_premium_gbp_m": "Annual premium (£m)",
        },
    )
    maximum = max(
        pricing["required_premium_gbp_m"].max(), pricing["annual_premium_gbp_m"].max()
    )
    pricing_fig.add_shape(
        type="line", x0=0, y0=0, x1=maximum, y1=maximum, line={"dash": "dash", "color": "#70e1c1"}
    )
    pricing_fig.update_layout(template=plot_template, height=470)
    st.plotly_chart(pricing_fig, width="stretch")

    structure = st.radio("Reinsurance structure", ["Quota share", "Excess of loss"], horizontal=True)
    reinsured = apply_reinsurance(simulation.losses, structure=structure)
    gross_var = np.quantile(reinsured["gross_loss_gbp_m"], confidence)
    net_var = np.quantile(reinsured["net_loss_gbp_m"], confidence)
    st.markdown(
        f'<div class="decision-card"><b>Tail-risk impact:</b> {structure} reduces '
        f'{confidence:.1%} simulated loss from <b>£{gross_var:,.1f}m</b> to '
        f'<b>£{net_var:,.1f}m</b>, after the illustrative reinsurance premium.</div>',
        unsafe_allow_html=True,
    )

with stress_tab:
    reverse = reverse_stress_lgd_multiplier(
        clean,
        loss_capacity_gbp_m=loss_capacity,
        confidence=confidence,
        simulations=min(simulations, 30_000),
    )
    s1, s2 = st.columns(2)
    s1.metric("Loss capacity", f"£{loss_capacity:,.0f}m")
    s2.metric("LGD multiplier to breach", f"{reverse['lgd_multiplier']:.2f}×")
    st.markdown(
        f'<div class="decision-card">At the selected confidence, portfolio loss reaches '
        f'<b>£{reverse["stressed_var_gbp_m"]:,.1f}m</b> when loss-given-default assumptions '
        f'are multiplied by <b>{reverse["lgd_multiplier"]:.2f}×</b>.</div>',
        unsafe_allow_html=True,
    )
    stress_grid = []
    for pd_multiplier in [1.0, 1.25, 1.5, 2.0]:
        for lgd_multiplier in [1.0, 1.15, 1.3, 1.5]:
            stressed = clean.copy()
            stressed["pd"] = np.minimum(stressed["pd"] * pd_multiplier, 0.999)
            stressed["lgd"] = np.minimum(stressed["lgd"] * lgd_multiplier, 1.0)
            result = simulate_export_credit_losses(
                stressed,
                simulations=min(simulations, 15_000),
                confidence=confidence,
                seed=42,
            )
            stress_grid.append(
                {
                    "PD multiplier": pd_multiplier,
                    "LGD multiplier": lgd_multiplier,
                    "Loss-at-risk (£m)": result.loss_var,
                }
            )
    heatmap_data = pd.DataFrame(stress_grid).pivot(
        index="LGD multiplier", columns="PD multiplier", values="Loss-at-risk (£m)"
    )
    heatmap = px.imshow(
        heatmap_data,
        text_auto=".0f",
        color_continuous_scale=teal_scale,
        labels={"x": "PD multiplier", "y": "LGD multiplier", "color": "Loss-at-risk (£m)"},
    )
    heatmap.update_layout(template=plot_template, height=430)
    st.plotly_chart(heatmap, width="stretch")

with operations_tab:
    st.subheader("Monthly portfolio-risk cycle")
    prior_portfolio = create_monthly_snapshot(portfolio)
    movement = risk_movement_attribution(prior_portfolio, portfolio)
    opening_el = movement["opening_el_gbp_m"].iloc[0]
    closing_el = movement["closing_el_gbp_m"].iloc[0]
    m1, m2, m3 = st.columns(3)
    m1.metric("Opening expected loss", f"£{opening_el:,.2f}m")
    m2.metric("Closing expected loss", f"£{closing_el:,.2f}m", f"£{closing_el-opening_el:+,.2f}m")
    m3.metric(
        "Reconciliation difference",
        f"£{movement['reconciliation_difference_gbp_m'].abs().max():.6f}m",
    )
    waterfall = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute"] + ["relative"] * len(movement) + ["total"],
            x=["Opening EL"] + movement["driver"].tolist() + ["Closing EL"],
            y=[opening_el] + movement["change_gbp_m"].tolist() + [closing_el],
            connector={"line": {"color": "#6b7f96"}},
            increasing={"marker": {"color": "#f0a44b"}},
            decreasing={"marker": {"color": "#70e1c1"}},
            totals={"marker": {"color": "#438ca3"}},
        )
    )
    waterfall.update_layout(template=plot_template, height=430, yaxis_title="Expected loss (£m)")
    st.plotly_chart(waterfall, width="stretch")

    st.subheader("Multi-year portfolio cash-flow forecast")
    cashflows = multi_year_cashflows(portfolio)
    forecast_fig = go.Figure()
    forecast_fig.add_bar(
        x=cashflows["year"], y=cashflows["expected_claims_gbp_m"], name="Expected claims"
    )
    forecast_fig.add_bar(
        x=cashflows["year"], y=-cashflows["premium_income_gbp_m"], name="Premium income"
    )
    forecast_fig.add_bar(
        x=cashflows["year"], y=-cashflows["delayed_recoveries_gbp_m"], name="Recoveries"
    )
    forecast_fig.update_layout(
        template=plot_template,
        barmode="relative",
        height=430,
        xaxis_title="Projection year",
        yaxis_title="Cash flow (£m)",
    )
    st.plotly_chart(forecast_fig, width="stretch")
    st.caption(
        "The demonstrator prior month is generated by a documented deterministic transformation; "
        "it is not a UKEF portfolio or an assertion about actual monthly movements."
    )

with apm_tab:
    st.subheader("Constrained Active Portfolio Management allocator")
    reinsurance_budget = st.slider("Illustrative reinsurance budget (£m)", 2.0, 30.0, 15.0, 1.0)
    constraint_1, constraint_2 = st.columns(2)
    max_country_share = constraint_1.slider(
        "Maximum programme spend per country", 15, 100, 35, 5, format="%d%%"
    ) / 100
    max_sector_share = constraint_2.slider(
        "Maximum programme spend per sector", 15, 100, 40, 5, format="%d%%"
    ) / 100
    apm = optimise_risk_transfer(
        portfolio,
        budget_gbp_m=reinsurance_budget,
        max_country_budget_share=max_country_share,
        max_sector_budget_share=max_sector_share,
        simulations=min(simulations, 12_000),
    )
    selected = apm[apm["recommended"]]
    a1, a2, a3 = st.columns(3)
    a1.metric("Deals selected", f"{len(selected)}")
    a2.metric("Reinsurance cost", f"£{selected['cost_gbp_m'].sum():,.2f}m")
    a3.metric(
        "Estimated tail-risk reduction",
        f"£{selected['tail_risk_reduction_gbp_m'].sum():,.1f}m",
    )
    apm_fig = px.scatter(
        apm,
        x="cost_gbp_m",
        y="tail_risk_reduction_gbp_m",
        size="covered_ead_gbp_m",
        color="recommended",
        hover_name="deal_id",
        hover_data=["country", "sector", "risk_reduction_per_cost"],
        labels={
            "cost_gbp_m": "Illustrative reinsurance cost (£m)",
            "tail_risk_reduction_gbp_m": "Estimated tail-risk reduction (£m)",
            "recommended": "Selected",
        },
    )
    apm_fig.update_layout(template=plot_template, height=470)
    st.plotly_chart(apm_fig, width="stretch")
    st.dataframe(
        apm[
            ["deal_id", "country", "sector", "cost_gbp_m", "tail_risk_reduction_gbp_m",
             "risk_reduction_per_cost", "recommended"]
        ],
        width="stretch",
        hide_index=True,
    )
    programme_concentration = risk_transfer_concentration(apm)
    if not programme_concentration.empty:
        concentration_fig = px.bar(
            programme_concentration,
            x="name",
            y="cost_share",
            color="dimension",
            barmode="group",
            labels={"name": "Country / sector", "cost_share": "Programme cost share"},
        )
        concentration_fig.update_layout(
            template=plot_template, height=390, yaxis_tickformat=".0%", xaxis_tickangle=-25
        )
        st.plotly_chart(concentration_fig, width="stretch")
    st.caption(
        "The mixed-integer optimiser maximises estimated tail-risk reduction while enforcing "
        "the selected total-budget, country and sector concentration constraints."
    )

with planning_tab:
    st.subheader("New-business portfolio planning")
    plan_1, plan_2, plan_3 = st.columns(3)
    commitment_budget = plan_1.number_input(
        "New covered-exposure budget (£m)", min_value=0.0, value=500.0, step=25.0
    )
    var_headroom = plan_2.number_input(
        "Incremental loss-at-risk headroom (£m)", min_value=0.0, value=150.0, step=10.0
    )
    strategic_weight = plan_3.number_input(
        "Strategic score value (£m)", min_value=0.0, value=1.0, step=0.25
    )
    pipeline_evaluation = evaluate_new_business_pipeline(
        portfolio,
        pipeline,
        simulations=min(simulations, 5_000),
        confidence=confidence,
    )
    plan = optimise_new_business_plan(
        portfolio,
        pipeline_evaluation,
        commitment_budget_gbp_m=commitment_budget,
        var_headroom_gbp_m=var_headroom,
        strategic_value_weight_gbp_m=strategic_weight,
    )
    approved = plan[plan["approved"]]
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Deals approved", f"{len(approved)} / {len(plan)}")
    p2.metric("Covered exposure approved", f"£{approved['covered_ead_gbp_m'].sum():,.1f}m")
    p3.metric("Incremental loss-at-risk", f"£{approved['incremental_var_gbp_m'].sum():,.1f}m")
    p4.metric("Annual economic value", f"£{approved['annual_economic_value_gbp_m'].sum():,.2f}m")
    plan_fig = px.scatter(
        plan,
        x="incremental_var_gbp_m",
        y="annual_economic_value_gbp_m",
        size="covered_ead_gbp_m",
        color="decision",
        hover_name="project",
        hover_data=["deal_id", "country", "sector", "strategic_score"],
        labels={
            "incremental_var_gbp_m": "Incremental loss-at-risk (£m)",
            "annual_economic_value_gbp_m": "Annual economic value (£m)",
            "decision": "Decision",
        },
        color_discrete_map={"Approve": "#70e1c1", "Hold": "#6b7f96"},
    )
    plan_fig.update_layout(template=plot_template, height=460)
    st.plotly_chart(plan_fig, width="stretch")
    st.dataframe(
        plan[
            [
                "deal_id",
                "project",
                "country",
                "sector",
                "covered_ead_gbp_m",
                "incremental_var_gbp_m",
                "annual_economic_value_gbp_m",
                "strategic_score",
                "decision",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
    combined_plan = build_approved_portfolio(portfolio, pipeline, plan)
    baseline_projection = multi_year_cashflows(portfolio)
    approved_projection = multi_year_cashflows(combined_plan)
    projection_comparison = pd.concat(
        [
            baseline_projection.assign(portfolio="Current portfolio"),
            approved_projection.assign(portfolio="After approved pipeline"),
        ],
        ignore_index=True,
    )
    exposure_fig = px.line(
        projection_comparison,
        x="year",
        y="surviving_exposure_gbp_m",
        color="portfolio",
        markers=True,
        labels={
            "year": "Projection year",
            "surviving_exposure_gbp_m": "Surviving exposure (£m)",
            "portfolio": "Portfolio",
        },
    )
    exposure_fig.update_layout(template=plot_template, height=400)
    st.plotly_chart(exposure_fig, width="stretch")
    st.caption(
        "Candidate transactions and strategic scores are fictional. The optimiser maximises "
        "economic and strategic value subject to commitment, loss-at-risk and country-limit constraints."
    )

with sovereign_tab:
    st.subheader("Sovereign migration and macro-credit scenarios")
    scenario_results = macro_scenario_comparison(
        portfolio,
        simulations=min(simulations, 15_000),
        confidence=confidence,
    )
    worst = scenario_results.iloc[0]
    base = scenario_results.loc[scenario_results["scenario"] == "Base"].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Base loss-at-risk", f"£{base['loss_var_gbp_m']:,.1f}m")
    c2.metric("Worst scenario", str(worst["scenario"]))
    c3.metric(
        "Worst-scenario increase",
        f"£{worst['change_in_var_gbp_m']:,.1f}m",
        f"{worst['change_in_var_pct']:.1%}",
    )
    scenario_long = scenario_results.melt(
        id_vars="scenario",
        value_vars=["expected_loss_gbp_m", "loss_var_gbp_m", "expected_shortfall_gbp_m"],
        var_name="metric",
        value_name="loss_gbp_m",
    )
    scenario_fig = px.bar(
        scenario_long,
        x="scenario",
        y="loss_gbp_m",
        color="metric",
        barmode="group",
        labels={"scenario": "", "loss_gbp_m": "Portfolio loss (£m)", "metric": "Metric"},
    )
    scenario_fig.update_layout(template=plot_template, height=440, xaxis_tickangle=-15)
    st.plotly_chart(scenario_fig, width="stretch")

    st.markdown("#### Five-year country-grade migration")
    migration_stress = st.toggle("Apply stressed migration matrix", value=False)
    grade_distribution, default_projection = migration_projection(
        portfolio,
        years=5,
        simulations=min(simulations, 12_000),
        stressed=migration_stress,
    )
    migration_fig = px.area(
        grade_distribution,
        x="year",
        y="portfolio_share",
        color="grade",
        category_orders={"grade": ["1", "2", "3", "4", "5", "6", "7", "D"]},
        labels={"year": "Projection year", "portfolio_share": "Simulated state share", "grade": "Grade"},
    )
    migration_fig.update_layout(
        template=plot_template,
        height=430,
        yaxis_tickformat=".0%",
        legend={"orientation": "h", "y": -0.25},
    )
    st.plotly_chart(migration_fig, width="stretch")
    end_projection = default_projection.iloc[-1]
    d1, d2 = st.columns(2)
    d1.metric(
        "Year-5 mean cumulative default loss",
        f"£{end_projection['mean_cumulative_default_loss_gbp_m']:,.1f}m",
    )
    d2.metric(
        "Year-5 95th percentile default loss",
        f"£{end_projection['p95_cumulative_default_loss_gbp_m']:,.1f}m",
    )

    st.markdown("#### PD and LGD parameter uncertainty")
    uncertainty = parameter_uncertainty(portfolio, draws=12_000)
    uncertainty_fig = px.histogram(
        x=uncertainty["draws"],
        nbins=55,
        labels={"x": "Portfolio expected loss (£m)", "y": "Frequency"},
        color_discrete_sequence=["#70e1c1"],
    )
    uncertainty_fig.add_vline(
        x=uncertainty["point_estimate_gbp_m"],
        line_dash="dash",
        line_color="#ffb86b",
        annotation_text="Point estimate",
    )
    uncertainty_fig.update_layout(template=plot_template, height=380, showlegend=False)
    st.plotly_chart(uncertainty_fig, width="stretch")
    st.markdown(
        f'<div class="decision-card"><b>90% parameter-uncertainty interval:</b> '
        f'£{uncertainty["p05_gbp_m"]:,.1f}m to £{uncertainty["p95_gbp_m"]:,.1f}m. '
        f'This measures uncertainty in PD and LGD estimates, separately from simulated default timing.</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Transition probabilities and scenario multipliers are transparent illustrative assumptions; "
        "they are not official UKEF, OECD or rating-agency calibrations."
    )

with validation_tab:
    st.subheader("Independent numerical validation")
    convergence = monte_carlo_convergence(
        portfolio, sample_sizes=(2_000, 5_000, 10_000, 25_000), confidence=confidence
    )
    convergence_long = convergence.melt(
        id_vars="simulations",
        value_vars=["loss_var_gbp_m", "expected_shortfall_gbp_m"],
        var_name="metric",
        value_name="value_gbp_m",
    )
    convergence_fig = px.line(
        convergence_long,
        x="simulations",
        y="value_gbp_m",
        color="metric",
        markers=True,
        labels={"simulations": "Monte Carlo scenarios", "value_gbp_m": "Loss (£m)", "metric": "Metric"},
    )
    convergence_fig.update_layout(template=plot_template, height=430)
    st.plotly_chart(convergence_fig, width="stretch")
    final_gap = abs(convergence.iloc[-2]["var_difference_from_benchmark_pct"])
    status = "Green" if final_gap <= 5 else "Amber" if final_gap <= 10 else "Red"
    st.markdown(
        f'<div class="decision-card"><b>Convergence control: {status}.</b> '
        f'The 10,000-scenario VaR differs from the 25,000-scenario benchmark by '
        f'<b>{final_gap:.2f}%</b>. Fixed seeds support reproducible challenge and review.</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(convergence, width="stretch", hide_index=True)
    st.markdown("#### Independent challenger model")
    challenger = challenger_model_comparison(
        portfolio, simulations=min(simulations, 25_000), confidence=confidence
    )
    challenger_long = challenger.melt(
        id_vars="model",
        value_vars=["expected_loss_gbp_m", "loss_var_gbp_m", "expected_shortfall_gbp_m"],
        var_name="metric",
        value_name="loss_gbp_m",
    )
    challenger_fig = px.bar(
        challenger_long,
        x="metric",
        y="loss_gbp_m",
        color="model",
        barmode="group",
        labels={"metric": "", "loss_gbp_m": "Portfolio loss (£m)", "model": "Model"},
    )
    challenger_fig.update_layout(template=plot_template, height=410)
    st.plotly_chart(challenger_fig, width="stretch")
    challenger_var_gap = challenger.iloc[1]["loss_var_gbp_m_difference_pct"]
    challenge_status = "Green" if abs(challenger_var_gap) <= 0.10 else "Amber"
    st.markdown(
        f'<div class="decision-card"><b>Challenger comparison: {challenge_status}.</b> '
        f'The one-factor challenger differs from the multi-factor primary VaR by '
        f'<b>{challenger_var_gap:+.1%}</b>. A material difference is a prompt for model '
        f'challenge, not automatic evidence that either model is correct.</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(challenger, width="stretch", hide_index=True)

with assurance_tab:
    st.subheader("Controlled model run and release gate")
    quality = data_quality_report(portfolio)
    assurance = assurance_gate(
        quality,
        convergence_gap_pct=final_gap,
        challenger_var_gap_pct=float(challenger_var_gap * 100),
    )
    manifest = build_run_manifest(
        portfolio,
        confidence=confidence,
        simulations=simulations,
    )
    assurance_markdown = assurance_report(assurance, manifest, quality)

    g1, g2, g3, g4 = st.columns(4)
    g1.metric("Release gate", assurance["rating"])
    g2.metric("Decision", assurance["decision"])
    g3.metric("Controls passed", f"{quality['status'].eq('Pass').sum()} / {len(quality)}")
    g4.metric("Run ID", manifest["run_id"])
    reasons = "<br>".join(f"• {reason}" for reason in assurance["reasons"])
    st.markdown(
        f'<div class="decision-card"><b>{assurance["rating"]}: '
        f'{assurance["decision"]}</b><br>{reasons}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("#### Data-quality controls")
    st.dataframe(quality, width="stretch", hide_index=True)
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown("#### Model inventory")
        st.dataframe(model_inventory(), width="stretch", hide_index=True)
    with right:
        st.markdown("#### Reproducible run manifest")
        st.json(manifest)
    download_1, download_2 = st.columns(2)
    download_1.download_button(
        "Download assurance report",
        data=assurance_markdown,
        file_name=f"model_assurance_{manifest['run_id']}.md",
        mime="text/markdown",
        width="stretch",
    )
    download_2.download_button(
        "Download run manifest",
        data=json.dumps(manifest, indent=2),
        file_name=f"run_manifest_{manifest['run_id']}.json",
        mime="application/json",
        width="stretch",
    )
    st.caption(
        "The gate combines automated data controls with convergence and challenger-model "
        "thresholds. It supports review; it does not replace accountable approval."
    )

with report_tab:
    report = executive_risk_report(clean, simulation)
    st.markdown(report)
    st.download_button(
        "Download committee report",
        data=report,
        file_name="export_credit_portfolio_risk_report.md",
        mime="text/markdown",
        width="stretch",
    )
    prior_portfolio = create_monthly_snapshot(portfolio)
    movement = risk_movement_attribution(prior_portfolio, portfolio)
    cashflows = multi_year_cashflows(portfolio)
    apm = optimise_reinsurance(portfolio, simulations=min(simulations, 12_000))
    convergence = monte_carlo_convergence(portfolio, confidence=confidence)
    workbook = management_workbook(portfolio, movement, cashflows, apm, convergence)
    st.download_button(
        "Download management information workbook",
        data=workbook,
        file_name="export_credit_management_information.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    st.download_button(
        "Download country limit report",
        data=limits.to_csv(index=False),
        file_name="country_limit_report.csv",
        mime="text/csv",
        width="stretch",
    )

st.caption(
    "Educational model using fictional deals. It does not reproduce UKEF PRISM, "
    "implement OECD premium rules, or provide underwriting or investment advice."
)
