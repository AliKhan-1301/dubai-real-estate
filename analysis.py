"""Clean the DLD sales, analyse prices and volumes, and export the dashboard data and README charts.

Run:  python analysis.py   (after load_data.py)
Writes dashboard-data.js, results/*.csv and results/charts/*.png.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT, CHARTS = Path("results"), Path("results/charts")
SALE_PROCEDURES = {"Sell", "Sell - Pre registration", "Delayed Sell", "Sale On Payment Plan"}
READY, OFFPLAN = "Existing Properties", "Off-Plan Properties"

# ---------- clean ----------
raw = pd.read_pickle("data/transactions.pkl")
log = []
def keep(name, frame):
    log.append({"step": name, "rows": len(frame)})
    return frame

d = keep("all transactions in the export", raw)
d = keep("sales only (mortgages and gifts removed)", d[d.trans_group_en == "Sales"])
d = keep("market sales only (developer and lease-to-own registrations removed)", d[d.procedure_name_en.isin(SALE_PROCEDURES)])
d = d.assign(date=pd.to_datetime(d.instance_date))
d = keep("1 Jan 2015 onwards (drops a few mistyped dates such as the year 1416)", d[d.date >= "2015-01-01"])
for c in ["actual_worth", "procedure_area"]:
    d[c] = pd.to_numeric(d[c])
d = keep("price at least AED 10,000", d[d.actual_worth >= 10_000].copy())
d["ppsm"] = d.actual_worth / d.procedure_area
bounds = d.groupby("property_type_en").ppsm.quantile([.005, .995]).unstack()
d = d.join(bounds, on="property_type_en")
d = keep("price per m² inside the 0.5th to 99.5th percentile of its property type", d[d.ppsm.between(d[0.005], d[0.995])])
d = d.drop(columns=[0.005, 0.995])
d["offplan"] = d.reg_type_en == OFFPLAN
d["month"] = d.date.dt.to_period("M").astype(str)
d["quarter"] = d.date.dt.to_period("Q").astype(str)

LAST = d.date.max()
L12 = d[d.date > LAST - pd.DateOffset(years=1)]
P12 = d[(d.date <= LAST - pd.DateOffset(years=1)) & (d.date > LAST - pd.DateOffset(years=2))]
units = lambda f: f[f.property_type_en == "Unit"]
med = lambda s: float(s.median()) if len(s) else None
pct = lambda a, b: round(100 * (a - b) / b, 1) if a is not None and b else None

# ---------- headline numbers ----------
kpi = {
    "as_of": LAST.strftime("%d %b %Y"),
    "l12_sales": len(L12), "p12_sales": len(P12),
    "l12_value_bn": round(L12.actual_worth.sum() / 1e9, 1), "p12_value_bn": round(P12.actual_worth.sum() / 1e9, 1),
    "l12_unit_ppsm": round(med(units(L12).ppsm)), "p12_unit_ppsm": round(med(units(P12).ppsm)),
    "l12_offplan_share": round(100 * L12.offplan.mean(), 1), "p12_offplan_share": round(100 * P12.offplan.mean(), 1),
}

# ---------- monthly volume by type and registration (the last month is partial) ----------
monthly = (d.groupby(["month", "property_type_en", "reg_type_en"])
             .agg(n=("transaction_id", "size"), value=("actual_worth", "sum")).reset_index())
months = sorted(d.month.unique())

# ---------- quarterly median price per m² for units and villas, ready vs off-plan ----------
qp = (d[d.property_type_en.isin(["Unit", "Villa"])]
        .groupby(["quarter", "property_type_en", "reg_type_en"]).ppsm.agg(["median", "size"]).reset_index())
quarters = sorted(d.quarter.unique())

# ---------- areas: last 12 months, with growth against the prior year and against 2022 ----------
u = units(d)
u22 = u[u.date.dt.year == 2022].groupby("area_name_en").ppsm.agg(["median", "size"])
uP = units(P12).groupby("area_name_en").ppsm.agg(["median", "size"])
areas = (L12.groupby("area_name_en").agg(sales=("transaction_id", "size"), value=("actual_worth", "sum"),
                                         median_price=("actual_worth", "median"), offplan_share=("offplan", "mean")))
uL = units(L12).groupby("area_name_en").ppsm.agg(["median", "size"])
vL = L12[L12.property_type_en == "Villa"].groupby("area_name_en").ppsm.agg(["median", "size"])
areas["unit_ppsm"] = uL["median"].where(uL["size"] >= 50)
areas["villa_ppsm"] = vL["median"].where(vL["size"] >= 50)
areas["unit_yoy_pct"] = (100 * (uL["median"] / uP["median"] - 1)).where((uL["size"] >= 100) & (uP["size"] >= 100))
areas["unit_vs_2022_pct"] = (100 * (uL["median"] / u22["median"] - 1)).where((uL["size"] >= 100) & (u22["size"] >= 100))
areas = areas[areas.sales >= 300].sort_values("sales", ascending=False)
areas["offplan_share"] *= 100
# DLD names land areas officially ("Al Barsha South Fourth"); the most common master project gives the name buyers use (JVC)
areas["known_as"] = L12.dropna(subset=["master_project_en"]).groupby("area_name_en").master_project_en.agg(lambda s: s.mode().iat[0])

# quarterly unit price history for each listed area (a quarter needs 20 sales to count)
hist = (u[u.date >= "2019-01-01"].groupby(["area_name_en", "quarter"]).ppsm.agg(["median", "size"]).reset_index())
hist = hist[hist["size"] >= 20]
hq = sorted(u[u.date >= "2019-01-01"].quarter.unique())
dubai_hist = u[u.date >= "2019-01-01"].groupby("quarter").ppsm.median()

# ---------- bedrooms (units, last 12 months) ----------
ROOMS = ["Studio", "1 B/R", "2 B/R", "3 B/R", "4 B/R"]
rooms = (units(L12)[units(L12).rooms_en.isin(ROOMS)].groupby("rooms_en")
         .agg(sales=("transaction_id", "size"), median_price=("actual_worth", "median"),
              median_ppsm=("ppsm", "median"), median_size=("procedure_area", "median")).reindex(ROOMS))

# ---------- master projects (last 12 months) ----------
projects = (L12.dropna(subset=["master_project_en"]).groupby("master_project_en")
            .agg(sales=("transaction_id", "size"), value=("actual_worth", "sum"), offplan_share=("offplan", "mean"))
            .sort_values("sales", ascending=False).head(15))
projects["offplan_share"] *= 100

# ---------- cross-check against DLD's own yearly totals ----------
official = pd.read_csv("data/raw/Real_Estate_Transactions_quarterly.csv")
off = (official[(official.Title == "Sales") & (official.Description == "Number")]
       .groupby("Year").Value.sum())
mine_all = raw[raw.trans_group_en == "Sales"].assign(y=pd.to_datetime(raw.instance_date).dt.year).groupby("y").size()
mine_ready = (raw[(raw.trans_group_en == "Sales") & (raw.procedure_name_en != "Sell - Pre registration")]
              .assign(y=pd.to_datetime(raw.instance_date).dt.year).groupby("y").size())
check = pd.DataFrame({"dld_published_sales": off, "export_all_sales": mine_all, "export_excl_preregistration": mine_ready}).loc[2019:2026].dropna(subset=["dld_published_sales"])
check["gap_pct"] = (100 * (check.export_all_sales / check.dld_published_sales - 1)).round(1)

# ---------- self-checks ----------
assert abs(monthly.n.sum() - len(d)) == 0, "monthly counts must add up to all cleaned sales"
assert 5_000 < kpi["l12_unit_ppsm"] < 60_000, "unit price per m² outside a plausible Dubai range"
assert areas.sales.is_monotonic_decreasing and len(areas) > 20
assert (qp["median"] > 0).all()

# ---------- write outputs ----------
OUT.mkdir(exist_ok=True); CHARTS.mkdir(parents=True, exist_ok=True)
for name, frame in [("cleaning_log", pd.DataFrame(log)), ("areas_last_12_months", areas), ("bedrooms_last_12_months", rooms),
                    ("master_projects_last_12_months", projects), ("check_against_dld_totals", check)]:
    frame.round(1).to_csv(OUT / f"{name}.csv")
r0 = lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x))
r1 = lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)
data = {
    "kpi": kpi, "log": log, "months": months, "quarters": quarters, "hist_quarters": hq,
    "monthly": [[months.index(m), t, int(o == OFFPLAN), int(n), round(v / 1e6, 1)] for m, t, o, n, v in monthly.itertuples(index=False)],
    "price": [[quarters.index(q), t, int(o == OFFPLAN), round(m), int(s)] for q, t, o, m, s in qp.itertuples(index=False)],
    "dubai_hist": [[hq.index(q), round(m)] for q, m in dubai_hist.items()],
    "areas": [{"area": a, "known_as": r.known_as if isinstance(r.known_as, str) else "", "sales": int(r.sales), "value_m": round(r.value / 1e6), "median_price": r0(r.median_price),
               "offplan": r1(r.offplan_share), "unit_ppsm": r0(r.unit_ppsm), "villa_ppsm": r0(r.villa_ppsm),
               "yoy": r1(r.unit_yoy_pct), "vs2022": r1(r.unit_vs_2022_pct)} for a, r in areas.iterrows()],
    "hist": {a: [[hq.index(q), round(m)] for _, q, m, _s in g.itertuples(index=False)] for a, g in hist[hist.area_name_en.isin(areas.index)].groupby("area_name_en")},
    "rooms": [{"rooms": k, "sales": int(r.sales), "median_price": r0(r.median_price), "ppsm": r0(r.median_ppsm), "size": r1(r.median_size)} for k, r in rooms.iterrows()],
    "projects": [{"project": k, "sales": int(r.sales), "value_m": round(r.value / 1e6), "offplan": r1(r.offplan_share)} for k, r in projects.iterrows()],
    "check": [{"year": int(y), **{k: int(v) if k != "gap_pct" else float(v) for k, v in r.items()}} for y, r in check.iterrows()],
}
Path("dashboard-data.js").write_text("// generated by analysis.py\nconst DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")

plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10, "figure.facecolor": "#f7f6f2", "axes.facecolor": "#f7f6f2", "savefig.facecolor": "#f7f6f2", "text.color": "#121212", "axes.labelcolor": "#66655f", "xtick.color": "#66655f", "ytick.color": "#66655f", "axes.edgecolor": "#dcdad2"})
vol = d[d.month < LAST.strftime("%Y-%m")].groupby(["month", "offplan"]).size().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(10, 4))
ax.bar(vol.index, vol[False], color="#b3b0a6", label="ready (existing)", width=1)
ax.bar(vol.index, vol[True], bottom=vol[False], color="#ff4f00", label="off-plan", width=1)
ax.set_xticks(vol.index[::12], [m[:4] for m in vol.index[::12]]); ax.legend(frameon=False)
ax.set_title("Dubai property sales per month, 2015 to 2026", loc="left"); ax.set_ylabel("sales")
fig.tight_layout(); fig.savefig(CHARTS / "monthly_sales.png", dpi=150); plt.close(fig)

pr = qp[qp.property_type_en == "Unit"].pivot(index="quarter", columns="reg_type_en", values="median")
fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(pr.index, pr[READY], color="#121212", label="ready"); ax.plot(pr.index, pr[OFFPLAN], color="#ff4f00", label="off-plan")
ax.set_xticks(pr.index[::4], [q[:4] for q in pr.index[::4]]); ax.legend(frameon=False)
ax.set_title("Median apartment price per m² (AED), by quarter", loc="left")
fig.tight_layout(); fig.savefig(CHARTS / "unit_price_trend.png", dpi=150); plt.close(fig)

sc = areas.dropna(subset=["unit_ppsm", "unit_vs_2022_pct"])
fig, ax = plt.subplots(figsize=(9, 6))
ax.scatter(sc.unit_ppsm, sc.unit_vs_2022_pct, s=sc.sales / 40, color="#ff4f00", alpha=.55)
for a, r in sc.nlargest(12, "sales").iterrows():
    ax.annotate(a, (r.unit_ppsm, r.unit_vs_2022_pct), fontsize=7, xytext=(4, 2), textcoords="offset points")
ax.axhline(sc.unit_vs_2022_pct.median(), color="#66655f", lw=.8, ls="--"); ax.axvline(sc.unit_ppsm.median(), color="#66655f", lw=.8, ls="--")
ax.set_xlabel("median apartment price per m², last 12 months (AED)"); ax.set_ylabel("change since 2022 (%)")
ax.set_title("Price level against growth since 2022, by area (bubble = sales)", loc="left")
fig.tight_layout(); fig.savefig(CHARTS / "area_quadrant.png", dpi=150); plt.close(fig)

print(json.dumps(kpi, indent=1)); print(pd.DataFrame(log).to_string(index=False)); print(check.to_string())
print(areas.head(15).round(1).to_string()); print(rooms.round(0).to_string()); print(projects.head(8).round(0).to_string())
print("checks passed")
