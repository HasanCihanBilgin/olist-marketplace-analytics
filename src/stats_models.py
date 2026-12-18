"""
Statistical models behind the main findings.

1. Late delivery -> negative review
   Logistic regression on delivered, reviewed orders. The controls take out
   things that could make an order both more likely to be late AND more likely
   to get a bad review (order size, freight, distance, category, state, month,
   number of sellers). Reported as an odds ratio and as an average marginal
   effect in percentage points, which is easier to explain to managers.

2. Late first delivery -> customer comes back within 180 days
   Two-proportion test plus the same logistic model with controls, on
   customers whose 180-day follow-up window is complete.

This is observational data: the models reduce confounding, they do not prove
causation. That limitation is stated in the README.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

TOP_CATEGORIES = 15
REGIONS = {
    "North": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Northeast": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Center-West": ["DF", "GO", "MT", "MS"],
    "Southeast": ["ES", "MG", "RJ", "SP"],
    "South": ["PR", "RS", "SC"],
}
STATE_TO_REGION = {state: region for region, states in REGIONS.items() for state in states}


def average_marginal_effect(model, var: str) -> tuple[float, float, float]:
    """Average change in predicted probability when a 0/1 variable goes 0 -> 1
    for every observation, with a 95% CI from the delta method.
    (Written out by hand because statsmodels' get_margeff needs far more memory
    on ~90k rows with many dummy variables.)"""
    X = np.asarray(model.model.exog, dtype=float)
    j = model.model.exog_names.index(var)
    beta = np.asarray(model.params, dtype=float)
    X1, X0 = X.copy(), X.copy()
    X1[:, j], X0[:, j] = 1.0, 0.0
    p1 = 1 / (1 + np.exp(-X1 @ beta))
    p0 = 1 / (1 + np.exp(-X0 @ beta))
    ame = float(np.mean(p1 - p0))
    grad = ((p1 * (1 - p1))[:, None] * X1 - (p0 * (1 - p0))[:, None] * X0).mean(axis=0)
    se = float(np.sqrt(grad @ np.asarray(model.cov_params()) @ grad))
    return ame, ame - 1.96 * se, ame + 1.96 * se


def _common_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    top = df["main_category"].value_counts().index[:TOP_CATEGORIES]
    df["category"] = np.where(df["main_category"].isin(top), df["main_category"], "other")
    df["log_order_value"] = np.log1p(df["order_value"].astype(float))
    df["freight_ratio"] = (df["freight_value"].astype(float) / df["order_value"].astype(float)).clip(0, 1)
    df["log_distance"] = np.log1p(df["distance_km"].astype(float))
    df["multi_seller"] = (df["sellers_count"] > 1).astype(int)
    df["month"] = df["purchase_month"].astype(str)
    df["region"] = df["customer_state"].map(STATE_TO_REGION)
    return df


def late_delivery_effect_on_reviews(orders: pd.DataFrame) -> dict:
    df = orders[
        orders["is_delivered"]
        & orders["review_score"].notna()
        & orders["in_analysis_window"]
        & orders["distance_km"].notna()
        & orders["order_value"].notna()
    ]
    df = _common_features(df)
    df["negative"] = df["is_negative_review"].astype(int)
    df["late"] = df["is_late"].astype(int)

    raw_late = df.loc[df["late"] == 1, "negative"].mean()
    raw_on_time = df.loc[df["late"] == 0, "negative"].mean()

    model = smf.logit(
        "negative ~ late + log_order_value + freight_ratio + items_count + multi_seller"
        " + log_distance + C(category) + C(customer_state) + C(month)",
        data=df,
    ).fit(method="newton", disp=False, maxiter=100)
    assert model.mle_retvals["converged"], "review model did not converge"

    ci = model.conf_int().loc["late"]
    ame, ame_low, ame_high = average_marginal_effect(model, "late")

    return {
        "n_orders": int(len(df)),
        "n_late": int(df["late"].sum()),
        "negative_rate_late": float(raw_late),
        "negative_rate_on_time": float(raw_on_time),
        "odds_ratio": float(np.exp(model.params["late"])),
        "odds_ratio_ci_low": float(np.exp(ci[0])),
        "odds_ratio_ci_high": float(np.exp(ci[1])),
        "p_value": float(model.pvalues["late"]),
        "marginal_effect_pp": ame * 100,
        "marginal_effect_ci_low_pp": ame_low * 100,
        "marginal_effect_ci_high_pp": ame_high * 100,
        "pseudo_r2": float(model.prsquared),
    }


def late_first_delivery_effect_on_return(customers: pd.DataFrame, orders: pd.DataFrame) -> dict:
    first = orders[orders["customer_order_number"] == 1][[
        "customer_unique_id", "main_category", "order_value", "freight_value",
        "distance_km", "sellers_count", "items_count", "customer_state", "purchase_month",
    ]]
    # first orders from Jan 2017 (start of the analysis window) to Feb 2018
    # (last month with a complete 180-day follow-up)
    df = customers[
        customers["has_180d_followup"]
        & customers["first_order_delivered"]
        & (customers["cohort_month"] >= pd.Timestamp("2017-01-01"))
    ].merge(first, on="customer_unique_id", how="inner")
    df = df.dropna(subset=["distance_km", "order_value", "first_order_late"])
    df = _common_features(df)
    df["returned"] = df["returned_within_180d"].astype(int)
    df["late"] = df["first_order_late"].astype(int)

    late = df[df["late"] == 1]["returned"]
    on_time = df[df["late"] == 0]["returned"]
    p1, p0 = late.mean(), on_time.mean()
    diff = p1 - p0
    se = np.sqrt(p1 * (1 - p1) / len(late) + p0 * (1 - p0) / len(on_time))
    z_p = 2 * (1 - stats.norm.cdf(abs(diff) / se))

    # Only ~1,100 customers return, so region is used instead of 27 state
    # dummies (several small states have no returns and the model would not converge).
    model = smf.logit(
        "returned ~ late + log_order_value + freight_ratio + items_count + multi_seller"
        " + log_distance + C(category) + C(region) + C(month)",
        data=df,
    ).fit(method="newton", disp=False, maxiter=100)
    assert model.mle_retvals["converged"], "return model did not converge"
    ci = model.conf_int().loc["late"]

    return {
        "n_customers": int(len(df)),
        "n_late_first_order": int(len(late)),
        "return_rate_late": float(p1),
        "return_rate_on_time": float(p0),
        "difference_pp": float(diff * 100),
        "difference_ci_low_pp": float((diff - 1.96 * se) * 100),
        "difference_ci_high_pp": float((diff + 1.96 * se) * 100),
        "two_proportion_p_value": float(z_p),
        "adjusted_odds_ratio": float(np.exp(model.params["late"])),
        "adjusted_odds_ratio_ci_low": float(np.exp(ci[0])),
        "adjusted_odds_ratio_ci_high": float(np.exp(ci[1])),
        "adjusted_p_value": float(model.pvalues["late"]),
    }
