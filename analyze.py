"""
Day 3-4 analysis: EDA, KPI scorecard, cohort heatmap, statistical test, Excel export,
and auto-generated docs/audit.md + docs/executive_summary.md (numbers always match the data).
Run after run_all.py:  python analyze.py
"""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = Path(__file__).parent
OUT, DOCS = ROOT / "outputs", ROOT / "docs"
OUT.mkdir(exist_ok=True); DOCS.mkdir(exist_ok=True)
CUTOFF = pd.Timestamp("2026-06-30")
ACCENT, GREY = "#1f77b4", "#b0b0b0"

con = sqlite3.connect(ROOT / "data" / "pesapap.db")
users = pd.read_sql("SELECT * FROM users", con, parse_dates=["signup_date"])
txn = pd.read_sql("SELECT * FROM transactions", con, parse_dates=["txn_date"])
costs = pd.read_sql("SELECT * FROM channel_costs", con)
ok = txn[txn.status == "success"].merge(users[["user_id", "signup_date", "channel"]], on="user_id")
ok["day"] = (ok.txn_date - ok.signup_date).dt.days
ok["month"] = ok.txn_date.dt.to_period("M")

# ---------- per-user flags ----------
mature = users[(CUTOFF - users.signup_date).dt.days >= 59].copy()
ret_ids = set(ok[(ok.day >= 30) & (ok.day <= 59)].user_id)
w1_ids = set(ok[ok.day <= 7].user_id)
mature["retained_30d"] = mature.user_id.isin(ret_ids).astype(int)
mature["active_w1"] = mature.user_id.isin(w1_ids).astype(int)

# ---------- KPI scorecard ----------
mau = ok.groupby("month").user_id.nunique()
last, prev = mau.index[-1], mau.index[-2]
fee_m = ok.groupby("month").fee_kes.sum()
act = {m: set(g.user_id) for m, g in ok.groupby("month")}
months = list(mau.index)
churn = {m: len(act[p] - act[m]) / len(act[p]) for p, m in zip(months[:-1], months[1:])}
overall_ret = mature.retained_30d.mean()
kpi = pd.DataFrame([
    ("MAU (latest month, " + str(last) + ")", int(mau[last]), "Distinct users with >=1 successful txn in the calendar month"),
    ("Total successful value (KES)", round(ok.amount_kes.sum()), "Sum of amount_kes where status = success"),
    ("30-day retention", round(overall_ret * 100, 1), "% of users (60+ days observed) with a successful txn on days 30-59 after signup"),
    ("ARPU (latest month, KES)", round(fee_m[last] / mau[last], 2), "Fee revenue in month / MAU in month"),
    ("Monthly churn (latest month, %)", round(churn[last] * 100, 1), "Users active in t-1 and not in t / users active in t-1"),
    ("Week-1 activation (%)", round(mature.active_w1.mean() * 100, 1), "% of users with a successful txn within 7 days of signup"),
], columns=["KPI", "Value", "Definition"])
kpi.to_csv(OUT / "kpi_scorecard.csv", index=False)

# ---------- retention by channel + cost per retained user ----------
ch = mature.groupby("channel").agg(users=("user_id", "size"), retained=("retained_30d", "sum"),
                                   retention_pct=("retained_30d", lambda s: s.mean() * 100)).round(1)
value = ok.groupby("channel").amount_kes.sum().round()
arpu_ch = (ok.groupby("channel").fee_kes.sum() / ok.groupby("channel").user_id.nunique()).round(1)
spend = costs.groupby("channel").spend_kes.sum()
signups = users.groupby("channel").size()
ch["cpa_kes"] = (spend / signups).round(0)
ch["cost_per_retained_kes"] = (ch.cpa_kes / (ch.retention_pct / 100)).round(0)
ch["total_value_kes"] = value
ch["fee_per_active_user_kes"] = arpu_ch
ch = ch.sort_values("retention_pct", ascending=False)

# ---------- statistical tests ----------
a = mature[mature.channel == "Referral"].retained_30d
b = mature[mature.channel == "Paid Social"].retained_30d
n1, n2, p1, p2 = len(a), len(b), a.mean(), b.mean()
pp = (p1 - p2) * 100
pool = (a.sum() + b.sum()) / (n1 + n2)
z = (p1 - p2) / np.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
pval = 2 * (1 - stats.norm.cdf(abs(z)))
se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
ci = ((p1 - p2 - 1.96 * se) * 100, (p1 - p2 + 1.96 * se) * 100)
h = 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))
tab = pd.crosstab(mature.channel, mature.retained_30d)
chi2, p_chi, dof, exp = stats.chi2_contingency(tab)
tab_w = pd.crosstab(mature.active_w1, mature.retained_30d)
chi_w, p_w, _, _ = stats.chi2_contingency(tab_w)
ret_w1 = mature.groupby("active_w1").retained_30d.mean() * 100
pd.DataFrame([
    ("Two-proportion z-test: Referral vs Paid Social", round(z, 2), p1 * 100, p2 * 100, round(pp, 1), f"{ci[0]:.1f} to {ci[1]:.1f}", pval, round(h, 2)),
    ("Chi-square: retention across 5 channels", round(chi2, 1), None, None, None, None, p_chi, None),
    ("Chi-square: week-1 activation vs retention", round(chi_w, 1), ret_w1.get(1), ret_w1.get(0), None, None, p_w, None),
], columns=["test", "statistic", "group1_pct", "group2_pct", "diff_pp", "ci95_pp", "p_value", "cohens_h"]).to_csv(OUT / "stat_tests.csv", index=False)

# ---------- cohort retention table (30-day periods) ----------
ok["period"] = ok.day // 30
u = users.assign(cohort=users.signup_date.dt.to_period("M"))
active = ok.groupby([ok.user_id.map(u.set_index("user_id").cohort), "period"]).user_id.nunique().unstack(fill_value=0)
size = u.groupby("cohort").size()
coh = active.div(size, axis=0) * 100
# blank out periods not yet fully observed
for c in coh.index:
    for k in coh.columns:
        if (c.to_timestamp() + pd.Timedelta(days=30 * (k + 1))) > CUTOFF:
            coh.loc[c, k] = np.nan
coh = coh.iloc[:, :7].round(1); coh.index.name = "cohort"
coh.to_csv(OUT / "cohort_retention.csv")

# ---------- charts ----------
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(np.log10(ok.amount_kes), bins=40, color=ACCENT)
ax.set_xlabel("log10(amount, KES)"); ax.set_ylabel("Transactions")
ax.set_title("Transaction amounts are right-skewed: median KES %s" % f"{ok.amount_kes.median():,.0f}")
fig.tight_layout(); fig.savefig(OUT / "01_amount_distribution.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
cs = ch.sort_values("retention_pct")
ax.barh(cs.index, cs.retention_pct, color=[ACCENT if c == "Referral" else GREY for c in cs.index])
for i, v in enumerate(cs.retention_pct): ax.text(v + 0.5, i, f"{v:.1f}%", va="center")
ax.set_xlabel("30-day retention (%)"); ax.set_title("Referral users retain best; Paid Social worst")
fig.tight_layout(); fig.savefig(OUT / "02_retention_by_channel.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot([str(m) for m in mau.index], mau.values, color=ACCENT, marker="o")
ax.set_ylabel("Monthly active users"); ax.set_title("MAU trend")
plt.setp(ax.get_xticklabels(), rotation=60, ha="right")
fig.tight_layout(); fig.savefig(OUT / "03_mau_trend.png", dpi=150); plt.close(fig)

vt = ok.groupby("txn_type").amount_kes.sum().sort_values()
fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(vt.index, vt.values / 1e6, color=ACCENT)
ax.set_xlabel("Value (KES millions)"); ax.set_title("Value by transaction type")
fig.tight_layout(); fig.savefig(OUT / "04_value_by_type.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 6))
im = ax.imshow(coh.values, cmap="Blues", aspect="auto")
ax.set_xticks(range(coh.shape[1])); ax.set_xticklabels([f"M{k}" for k in coh.columns])
ax.set_yticks(range(len(coh))); ax.set_yticklabels([str(c) for c in coh.index])
for i in range(coh.shape[0]):
    for j in range(coh.shape[1]):
        if not np.isnan(coh.values[i, j]): ax.text(j, i, f"{coh.values[i, j]:.0f}", ha="center", va="center", fontsize=8)
ax.set_title("Cohort retention: % of signup cohort active in each 30-day period")
fig.colorbar(im, ax=ax, label="% active"); fig.tight_layout()
fig.savefig(OUT / "05_cohort_heatmap.png", dpi=150); plt.close(fig)

# ---------- concentration ----------
pu = ok.groupby("user_id").amount_kes.sum().sort_values(ascending=False)
top10 = pu.head(int(len(pu) * 0.1)).sum() / pu.sum() * 100

# ---------- Excel export ----------
with pd.ExcelWriter(OUT / "summary_table.xlsx", engine="openpyxl") as xw:
    ch.reset_index().rename(columns={"channel": "Channel"}).to_excel(xw, sheet_name="Channel summary", index=False)
    kpi.to_excel(xw, sheet_name="KPI scorecard", index=False)
    pd.read_csv(OUT / "stat_tests.csv").to_excel(xw, sheet_name="Statistical tests", index=False)
    coh.reset_index().assign(cohort=lambda d: d.cohort.astype(str)).to_excel(xw, sheet_name="Cohort retention", index=False)
    from openpyxl.styles import Font, PatternFill
    for ws in xw.book.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E78")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(60, max(12, max(len(str(c.value or "")) for c in col) + 2))

# ---------- auto-generated docs ----------
log = pd.read_csv(OUT / "cleaning_log.csv")
dim = {"duplicate": "Uniqueness", "standardised": "Consistency", "missing": "Completeness", "invalid": "Validity",
       "non_positive": "Validity", "over_limit": "Accuracy", "outlier": "Accuracy", "future": "Timeliness",
       "bad_signup": "Timeliness", "before_signup": "Timeliness", "orphan": "Validity (referential)",
       "pseudonymised": "Privacy"}
def fp(p):
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"
def dimension(rule):
    for k, v in dim.items():
        if k in rule: return v
    return "Other"
rows = "\n".join(f"| {dimension(r.rule)} | {r.table} | `{r.rule}` | {r.rows_affected:,} | {r.justification} |" for r in log.itertuples())
(DOCS / "audit.md").write_text(f"# Data quality audit (six dimensions)\n\n| Dimension | Table | Rule | Rows affected | Justification |\n|---|---|---|---|---|\n{rows}\n\nSource: `outputs/cleaning_log.csv`, produced by `src/clean.py`.\n")

best, worst = ch.index[0], ch.index[-1]
paid_share = spend["Paid Social"] / spend.sum() * 100
shift = 0.25 * spend["Paid Social"]
extra_retained = shift / ch.loc["Referral", "cost_per_retained_kes"] - shift / ch.loc["Paid Social", "cost_per_retained_kes"]
sig = "statistically significant" if pval < 0.05 else "not statistically significant"
(DOCS / "executive_summary.md").write_text(f"""# Executive summary: what drives active usage and churn at PesaPap

## Big idea
Acquisition channel quality, not volume, drives retention: Referral users stay {pp:.1f} percentage points more often than Paid Social users, and each retained Referral user costs about KES {ch.loc['Referral','cost_per_retained_kes']:,.0f} versus KES {ch.loc['Paid Social','cost_per_retained_kes']:,.0f} for Paid Social.

## Key findings
1. **Retention differs sharply by channel.** 30-day retention is {ch.loc[best,'retention_pct']:.1f}% for {best} and {ch.loc[worst,'retention_pct']:.1f}% for {worst} (overall {overall_ret*100:.1f}%). The gap between Referral and Paid Social is {pp:.1f} pp (95% CI {ci[0]:.1f} to {ci[1]:.1f}; z = {z:.2f}, p {fp(pval)}; Cohen's h = {h:.2f}), which is {sig}.
2. **Early activation predicts retention.** Users who transact within 7 days retain at {ret_w1.get(1,float('nan')):.1f}% versus {ret_w1.get(0,float('nan')):.1f}% for those who do not (chi-square p {fp(p_w)}).
3. **Value is concentrated.** The top 10% of users generate {top10:.1f}% of successful transaction value. Latest-month MAU is {int(mau[last]):,} with monthly churn of {churn[last]*100:.1f}%.

## Recommendations
| Action | Owner | Expected impact |
|---|---|---|
| Move 25% of Paid Social budget (about KES {shift:,.0f}) to Referral incentives | Head of Growth | About {extra_retained:,.0f} more retained users for the same spend, using cost per retained user |
| Add an onboarding nudge (first-transaction prompt) in days 0-7 | Product | Lifts week-1 activation, the strongest early predictor of retention |
| Track cost per retained user, not cost per signup, in channel reviews | Growth analytics | Prevents cheap but low-quality channels from looking efficient |

## Business impact
Paid Social takes {paid_share:.0f}% of acquisition spend but has the lowest retention. Reallocating a quarter of it to Referral yields the retained-user gain above at constant budget.

## Limitations
- The data is synthetic, generated with a built-in channel effect, so the size of the gap shows the method works and not that real PesaPap users behave this way.
- Association, not causation: channels may attract different kinds of users. A randomised budget test would confirm the effect.
- Cost per retained user assumes the 30-day retention rate holds for new spend, and diminishing returns on Referral are not modelled.
- 30-day retention covers only users with 60+ days of observation, so very recent signups are excluded.
""")

print(kpi.to_string(index=False)); print("\n", ch.to_string()); print("\nTests:\n", pd.read_csv(OUT / "stat_tests.csv").to_string(index=False))
print(f"\nTop 10% of users = {top10:.1f}% of value; extra retained from reallocation = {extra_retained:,.0f}")
print("Files in outputs:", sorted(p.name for p in OUT.iterdir()))
