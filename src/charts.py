"""
Static charts for the README and the decision memo (PNG, 150 dpi).
Colors: blue = main series / good, orange = problem, light blue = second series.
Every chart title states the finding; the subtitle states what is measured.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

FIG_DIR = Path(__file__).resolve().parents[1] / "reports" / "figures"

BLUE, LIGHT_BLUE, ORANGE = "#257de0", "#9dc8f7", "#f47230"
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": INK_2,
    "axes.titlecolor": INK,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 26,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": INK_2,
    "ytick.color": INK_2,
    "legend.frameon": False,
    "figure.dpi": 150,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})

pct = mtick.PercentFormatter(xmax=1, decimals=0)


def _subtitle(ax, text: str) -> None:
    ax.text(0, 1.02, text, transform=ax.transAxes, color=INK_2, fontsize=9.5, va="bottom")


def _save(fig, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)
    print(f"  chart {name}.png")


def monthly_gmv(t: dict) -> None:
    d = t["02_monthly_trend"].copy()
    d["month"] = pd.to_datetime(d["purchase_month"])
    fig, ax = plt.subplots(figsize=(9, 4))
    colors = [ORANGE if m.month == 11 and m.year == 2017 else BLUE for m in d["month"]]
    ax.bar(d["month"], d["gmv_brl"], width=22, color=colors)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"R${v/1e6:.1f}M"))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, d["gmv_brl"].max() * 1.15)
    bf = d.loc[d["month"] == "2017-11-01"].iloc[0]
    ax.annotate("Black Friday\nNov 2017", (bf["month"], bf["gmv_brl"]), xytext=(0, 8),
                textcoords="offset points", ha="center", fontsize=8.5, color=INK_2)
    growth = d.loc[d["month"].between("2018-01-01", "2018-08-01"), "gmv_brl"].sum() / \
        d.loc[d["month"].between("2017-01-01", "2017-08-01"), "gmv_brl"].sum() - 1
    ax.set_title(f"GMV grew {growth:.0%} year over year (Jan–Aug 2018 vs 2017)")
    _subtitle(ax, "Monthly GMV in Brazilian reais (items only, excluding freight and cancelled orders)")
    _save(fig, "01_monthly_gmv")


def delay_vs_reviews(t: dict) -> None:
    d = t["03_review_by_delivery_delay"].copy()
    d["label"] = d["delivery_vs_promise"].str.split(". ", n=1).str[1].str.replace(" days", "\ndays").str.replace(
        "On the promised day", "On the\npromised day")
    late = d["delivery_vs_promise"].str.contains("late")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(d["label"], d["negative_review_rate"], color=np.where(late, ORANGE, BLUE), width=0.65)
    for i, r in d.iterrows():
        ax.text(i, r["negative_review_rate"] + 0.015, f"{r['negative_review_rate']:.0%}",
                ha="center", fontsize=9, color=INK)
    ax.yaxis.set_major_formatter(pct)
    ax.set_ylim(0, 0.9)
    ax.grid(axis="x", visible=False)
    ax.set_title("A delivery 4+ days late turns most customers into 1–2 star reviewers")
    _subtitle(ax, "Share of 1–2 star reviews by delivery date versus the date promised at checkout (delivered orders)")
    _save(fig, "02_delay_vs_negative_reviews")


def late_rate_and_reviews_monthly(t: dict) -> None:
    d = t["02_monthly_trend"].copy()
    d["month"] = pd.to_datetime(d["purchase_month"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True, gridspec_kw={"hspace": 0.35})
    a1.plot(d["month"], d["late_delivery_rate"], color=ORANGE, lw=2, marker="o", ms=4)
    a1.yaxis.set_major_formatter(pct)
    a1.set_ylim(0, 0.22)
    a1.set_title("Every spike in late deliveries is mirrored by a drop in review scores")
    _subtitle(a1, "Late delivery rate by month of purchase")
    a2.plot(d["month"], d["avg_review_score"], color=BLUE, lw=2, marker="o", ms=4)
    a2.set_ylim(3.6, 4.4)
    a2.text(0, 1.04, "Average review score (1–5)", transform=a2.transAxes, color=INK_2, fontsize=9.5)
    a2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    for m in ("2017-11-01", "2018-03-01"):
        r = d.loc[d["month"] == m].iloc[0]
        a1.annotate(f"{r['late_delivery_rate']:.0%}", (r["month"], r["late_delivery_rate"]), xytext=(0, 7),
                    textcoords="offset points", ha="center", fontsize=8.5, color=INK)
        a2.annotate(f"{r['avg_review_score']:.2f}", (r["month"], r["avg_review_score"]), xytext=(0, -15),
                    textcoords="offset points", ha="center", fontsize=8.5, color=INK)
    corr = d["late_delivery_rate"].corr(d["avg_review_score"])
    a2.text(1, 0.06, f"correlation r = {corr:.2f}", transform=a2.transAxes, ha="right", fontsize=9, color=INK_2)
    _save(fig, "03_late_rate_vs_reviews_monthly")


def model_effects(m: dict) -> None:
    r = m["model_late_delivery_negative_review"]
    c = m["model_late_first_delivery_return"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.5, 4), gridspec_kw={"wspace": 0.45})

    a1.bar(["On time", "Late"], [r["negative_rate_on_time"], r["negative_rate_late"]], color=[BLUE, ORANGE], width=0.55)
    for i, v in enumerate([r["negative_rate_on_time"], r["negative_rate_late"]]):
        a1.text(i, v + 0.02, f"{v:.0%}", ha="center", fontsize=10, color=INK)
    a1.yaxis.set_major_formatter(pct)
    a1.set_ylim(0, 0.75)
    a1.grid(axis="x", visible=False)
    a1.set_title("Review: strong effect", fontsize=11)
    _subtitle(a1, "1–2 star reviews, all delivered orders")
    a1.text(0.5, -0.2, f"Adjusted effect: +{r['marginal_effect_pp']:.0f} pp "
            f"(95% CI {r['marginal_effect_ci_low_pp']:.0f}–{r['marginal_effect_ci_high_pp']:.0f})",
            transform=a1.transAxes, ha="center", fontsize=9, color=INK_2)

    n_on = c["n_customers"] - c["n_late_first_order"]
    rates = [c["return_rate_on_time"], c["return_rate_late"]]
    ns = [n_on, c["n_late_first_order"]]
    errs = [1.96 * np.sqrt(p * (1 - p) / n) for p, n in zip(rates, ns)]
    a2.bar(["On time", "Late"], rates, yerr=errs, color=[BLUE, ORANGE], width=0.55,
           error_kw={"ecolor": INK_2, "capsize": 5, "lw": 1})
    for i, v in enumerate(rates):
        a2.text(i + 0.32, v, f"{v:.1%}", ha="left", va="center", fontsize=10, color=INK)
    a2.yaxis.set_major_formatter(mtick.PercentFormatter(xmax=1, decimals=1))
    a2.set_ylim(0, 0.03)
    a2.grid(axis="x", visible=False)
    a2.set_title("Repeat order: weak effect", fontsize=11)
    _subtitle(a2, "Ordered again within 180 days (first order)")
    a2.text(0.5, -0.2, f"Adjusted odds ratio {c['adjusted_odds_ratio']:.2f} "
            f"(95% CI {c['adjusted_odds_ratio_ci_low']:.2f}–{c['adjusted_odds_ratio_ci_high']:.2f})",
            transform=a2.transAxes, ha="center", fontsize=9, color=INK_2)
    fig.suptitle("A late delivery hurts the review far more than the chance of a repeat order",
                 x=0.125, y=1.13, ha="left", fontsize=13, fontweight="bold", color=INK)
    _save(fig, "04_late_delivery_effects")


def root_cause(t: dict) -> None:
    d = t["04_late_delivery_root_cause"].set_index("seller_handover").loc[["Seller on time", "Seller missed ship deadline"]]
    fig, ax = plt.subplots(figsize=(9, 2.6))
    left = 0
    for (name, r), color in zip(d.iterrows(), [BLUE, ORANGE]):
        share = r["share_of_all_late_orders"]
        ax.barh([0], [share], left=left, color=color, height=0.55, edgecolor="white", linewidth=2)
        short = "seller shipped on time" if name == "Seller on time" else "seller shipped late"
        ax.text(left + share / 2, 0, f"{share:.0%}\n{short}",
                ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        left += share
    ax.set_xlim(0, 1)
    ax.set_yticks([])
    ax.xaxis.set_major_formatter(pct)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    on, off = d.loc["Seller on time", "late_rate"], d.loc["Seller missed ship deadline", "late_rate"]
    ax.set_title(f"{d.loc['Seller on time', 'share_of_all_late_orders']:.0%} of late orders were handed to the carrier on time")
    _subtitle(ax, f"All late deliveries by seller handover. Late rate: {on:.1%} when the seller ships on time, "
                  f"{off:.1%} when it ships late")
    _save(fig, "05_late_delivery_root_cause")


def promise_accuracy(t: dict, m: dict) -> None:
    d = t["06_promise_accuracy"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.bar(d["days_vs_promise"], d["delivered_orders"], width=0.85,
           color=np.where(d["days_vs_promise"] > 0, ORANGE, BLUE))
    ax.axvline(0.5, color=INK_2, lw=1, ls="--")
    ax.text(1.2, ax.get_ylim()[1] * 0.9, "late →", color=INK_2, fontsize=9)
    ax.text(-0.2, ax.get_ylim()[1] * 0.9, "← early", color=INK_2, fontsize=9, ha="right")
    k = m["kpis"]
    ax.set_title(f"Olist promises {k['avg_promised_days']:.0f} days on average but delivers in {k['median_delivery_days']:.0f}")
    _subtitle(ax, "Delivered orders by days between actual delivery and the promised date")
    ax.set_xlabel("Days versus promised delivery date")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="x", visible=False)
    _save(fig, "06_promise_accuracy")


def states(t: dict) -> None:
    d = t["05_delivery_by_state"].nlargest(15, "delivered_orders").sort_values("late_rate")
    fig, ax = plt.subplots(figsize=(9, 5))
    avg = d["late_orders"].sum() / d["delivered_orders"].sum()
    ax.barh(d["customer_state"], d["late_rate"], color=np.where(d["late_rate"] > avg * 1.5, ORANGE, BLUE), height=0.7)
    for y, (_, r) in enumerate(d.iterrows()):
        ax.text(r["late_rate"] + 0.003, y, f"{r['late_rate']:.1%}  ·  {r['delivered_orders']:,} orders",
                va="center", fontsize=8.5, color=INK_2)
    ax.axvline(avg, color=INK_2, lw=1, ls="--")
    ax.xaxis.set_major_formatter(pct)
    ax.set_xlim(0, 0.24)
    ax.grid(axis="y", visible=False)
    ax.set_title("Rio de Janeiro and the Northeast are late 2–4x as often as São Paulo")
    _subtitle(ax, "Late delivery rate, 15 largest customer states (dashed line = average)")
    _save(fig, "07_late_rate_by_state")


def cohorts(t: dict) -> None:
    d = t["08_cohort_retention"]
    m = d.pivot(index="cohort_month", columns="months_since_first", values="retention_rate")
    m = m.loc[(m.index >= "2017-01-01") & (m.index <= "2018-02-01")]
    m.index = pd.to_datetime(m.index).strftime("%b %Y")
    fig, ax = plt.subplots(figsize=(9, 5.4))
    cmap = LinearSegmentedColormap.from_list("seq", ["#f4f8fd", "#9dc8f7", BLUE, "#0f4a96"])
    ax.imshow(m.values, cmap=cmap, vmin=0, vmax=0.006, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.1%}", ha="center", va="center", fontsize=7.5,
                        color="white" if v > 0.004 else INK)
    ax.set_xticks(range(m.shape[1]), m.columns)
    ax.set_yticks(range(m.shape[0]), m.index)
    ax.set_xlabel("Months after first purchase")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Fewer than 1 in 100 customers order again in any later month")
    _subtitle(ax, "Monthly cohorts: share of customers who order again N months after their first purchase")
    _save(fig, "08_cohort_retention")


def sellers(t: dict) -> None:
    d = t["09_seller_concentration"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(len(d))
    w = 0.38
    ax.bar(x - w / 2 - 0.01, d["share_of_gmv"], w, color=BLUE, label="Share of GMV")
    ax.bar(x + w / 2 + 0.01, d["share_of_negative_reviews"], w, color=LIGHT_BLUE, label="Share of 1–2 star reviews")
    ax.set_xticks(x, ["Top 10%"] + [f"{i*10}–{i*10+10}%" for i in range(1, 9)] + ["Bottom 10%"], fontsize=8.5)
    ax.yaxis.set_major_formatter(pct)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    ax.set_title(f"The top 10% of sellers make {d.loc[0, 'share_of_gmv']:.0%} of GMV")
    _subtitle(ax, "Sellers grouped into deciles by GMV")
    _save(fig, "09_seller_concentration")


def make_all(t: dict, m: dict) -> None:
    monthly_gmv(t)
    delay_vs_reviews(t)
    late_rate_and_reviews_monthly(t)
    model_effects(m)
    root_cause(t)
    promise_accuracy(t, m)
    states(t)
    cohorts(t)
    sellers(t)
