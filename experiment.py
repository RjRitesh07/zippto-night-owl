"""M4 experiment readout. Run:  python experiment.py"""
import os
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from scipy import stats

root = Path(__file__).parent
os.chdir(root / "data")
con = duckdb.connect()
for f in ["cleaning.sql", "questions.sql"]:
    con.execute((root / f).read_text(encoding="utf-8"))

users = con.execute("""
SELECT e.customer_id, e.experiment_group grp,
 count(o.order_id) FILTER (NOT since_launch) pre_orders,
 coalesce(sum(gmv) FILTER (NOT since_launch),0) pre_gmv,
 count(o.order_id) FILTER (since_launch AND is_night) night_orders,
 coalesce(sum(gmv) FILTER (since_launch AND is_night),0) night_gmv,
 coalesce(sum(net_revenue-rider_cost-packaging_cost) FILTER (since_launch AND is_night),0) night_margin,
 count(o.order_id) FILTER (since_launch) all_orders,
 coalesce(sum(net_revenue-rider_cost-packaging_cost) FILTER (since_launch),0) all_margin
FROM read_csv('experiment_assignment.csv') e
LEFT JOIN order_margin o USING (customer_id)
GROUP BY 1,2
""").df()
users["night_converted"] = (users.night_orders > 0).astype(float)
t, c = users[users.grp == "free_delivery"], users[users.grp == "control"]

def compare(name, a, b):
    """Difference (free - control), 95% CI and Welch p-value."""
    d = a.mean() - b.mean()
    se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    p = stats.ttest_ind(a, b, equal_var=False).pvalue
    return dict(metric=name, control=b.mean(), free=a.mean(), diff=d,
                ci_low=d-1.96*se, ci_high=d+1.96*se, p_value=p)

def table(title, rows):
    print(f"\n{title}\n" + pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"))

# 1. Randomisation checks
print("Users:", len(c), "control,", len(t), "free")
print("Sample ratio p-value:", round(stats.chisquare([len(t), len(c)]).pvalue, 3))
table("Balance BEFORE launch (should show no real difference)",
      [compare(m, t[m], c[m]) for m in ["pre_orders", "pre_gmv"]])
cust = pd.read_csv("customers.csv").merge(users[["customer_id", "grp"]], on="customer_id")
for col in cust.columns:
    if col not in ("customer_id", "grp") and cust[col].nunique() <= 20:
        p = stats.chi2_contingency(pd.crosstab(cust[col], cust.grp)).pvalue
        print(f"Balance on {col}: p = {p:.3f}")

days = (pd.Timestamp("2026-09-28") - pd.to_datetime(cust.signup_date)).dt.days
table("Balance on days since signup", [compare("signup_age_days", days[cust.grp == "free_delivery"], days[cust.grp == "control"])])

# 2. Effects per assigned user
table("Effect of free delivery (8 weeks, per assigned user)",
      [compare(m, t[m], c[m]) for m in
       ["night_converted", "night_orders", "night_margin", "all_orders", "all_margin"]])

# Robustness: does the result survive adjusting for signup age and pre-launch orders?
adj = users.merge(cust[["customer_id"]].assign(age=days), on="customer_id")
X = np.column_stack([np.ones(len(adj)), adj.grp == "free_delivery", adj.age, adj.pre_orders]).astype(float)
print("\nAdjusted effect of free delivery")
for m in ["night_orders", "night_margin", "all_orders", "all_margin"]:
    y = adj[m].to_numpy(float)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    inv = np.linalg.inv(X.T @ X)
    e = y - X @ beta
    se = np.sqrt((inv @ (X.T * e**2) @ X @ inv)[1, 1])
    print(f"{m}: {beta[1]:.4f}  95% CI [{beta[1]-1.96*se:.4f}, {beta[1]+1.96*se:.4f}]")

# AOV is per order, but users were randomised, so use the delta method
def aov(g):
    x, y = g.night_orders, g.night_gmv
    r = y.sum()/x.sum()
    return r, (y - r*x).var()/(len(g)*x.mean()**2)
(rt, vt), (rc, vc) = aov(t), aov(c)
d, se = rt-rc, np.sqrt(vt+vc)
table("Night AOV (only people who ordered, so read with care)",
      [dict(control=rc, free=rt, diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
            p_value=2*stats.norm.sf(abs(d/se)))])

# 3. Novelty: does the lift fade week by week?
weekly = con.execute("""
SELECT customer_id, date_diff('day', DATE '2026-09-28', created_ist::DATE)//7 + 1 wk, count(*) n
FROM orders_clean WHERE since_launch AND is_night GROUP BY 1,2
""").df()
rows = []
for wk in sorted(weekly.wk.unique()):
    n = users.customer_id.map(weekly[weekly.wk == wk].set_index("customer_id").n).fillna(0)
    r = compare(f"week {wk}", n[users.grp == "free_delivery"], n[users.grp == "control"])
    r["lift_pct"] = 100*r["diff"]/r["control"]
    rows.append(r)
table("Weekly night orders per user", rows)
