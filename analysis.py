"""Monthly stock movements. Run with Python 3.12 from the project folder."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 1. Inspect the untouched file. The first line credits the source.
root = Path(__file__).resolve().parent
pd.set_option("display.max_columns", None)
raw = pd.read_csv(root / "Stocks.csv", comment="#")
print(raw.shape, raw.columns.tolist(), raw.dtypes, raw.head(), sep="\n")
print("Deep memory in bytes", raw.memory_usage(deep=True).sum())
print(pd.DataFrame({"missing": raw.isna().sum(), "percent": raw.isna().mean()*100}))
print("Exact duplicates", raw.duplicated().sum())
print("Missing fields per row", raw.isna().sum(axis=1).value_counts())

# 2. Validate labels and levels. Stop if the source changes unexpectedly.
prices = raw.drop_duplicates().copy()
prices.columns = prices.columns.str.strip().str.upper()
assert prices.columns.is_unique
prices["DATE"] = pd.to_datetime(prices.DATE, format="%Y-%m-%d", errors="coerce")
assert prices.DATE.notna().all()
prices = prices.set_index("DATE").sort_index()
numeric = prices.apply(pd.to_numeric, errors="coerce")
print("Failed conversions", (prices.notna() & numeric.isna()).sum().sum())
assert numeric.isna().equals(prices.isna())
assert numeric.stack().between(0, float("inf"), inclusive="neither").all()
monthly = numeric.dropna(how="all")
month = monthly.index.to_period("M")
print("Repeated months", monthly[month.duplicated(False)])
# Keep the first label only after verifying all values agree.
assert monthly.groupby(month).nunique(dropna=False).max().max() == 1
monthly = monthly.loc[~month.duplicated()].copy()
monthly.index = monthly.index.to_period("M")
assert monthly.index.equals(pd.period_range("1990-01", "2022-06", freq="M"))
for name, values in monthly.items():
    print(name, values.first_valid_index(), values.last_valid_index(), values.count())
    assert values.loc[values.first_valid_index():].notna().all()

# 3. EDA. A return compares consecutive monthly observations only.
stocks = monthly.columns.drop(["^GSPC", "^IXIC"])
returns = monthly.pct_change(fill_method=None)*100
market = returns["^GSPC"]
r = returns[stocks]
common = r.dropna()
print("Full histories", r.describe(), "Matched months", common.describe(), sep="\n")
print(r.stack().rename_axis(["month","ticker"]).reset_index().ticker.describe())
q1, q3 = r.quantile(.25), r.quantile(.75)
margin = 1.5*(q3-q1)
flags = (r < q1-margin) | (r > q3+margin)
print("IQR flags by stock", flags.sum())
# Compare stocks within the same market conditions.
state = pd.cut(market, [-float("inf"), -2, 2, float("inf")],
               labels=["Below or at -2%", "Above -2% to 2%", "Above 2%"])
print(state.describe())
conditional = common.groupby(state, observed=True).mean()
print(conditional, state.loc[common.index].value_counts(), common.corr().round(2))
print("Positive share", (common>0).mean(), "Extremes", r.stack().idxmin(), r.stack().idxmax())
print("Market extremes", market.idxmin(), market.min(), market.idxmax(), market.max())
print("Index correlation", market.corr(returns["^IXIC"]))

plt.style.use("seaborn-v0_8-whitegrid")
def save(fig, name):
    fig.tight_layout(pad=1.7)
    fig.savefig(root/name, dpi=150, bbox_inches="tight")
    plt.close(fig)

fig, ax = plt.subplots(2, 2, figsize=(13, 8))
monthly[stocks].count().plot.bar(ax=ax[0,0], color="#167c80", rot=0,
                                  title="Available months per stock", ylabel="Months")
market.hist(ax=ax[0,1], bins=28, color="#304f82")
ax[0,1].set(title="S&P 500 monthly changes", xlabel="Change (%)", ylabel="Months")
common.plot.box(ax=ax[1,0], title="Stock returns over matching months", ylabel="Return (%)")
ax[1,1].scatter(market, r.AAPL, alpha=.45, color="#167c80", s=17)
ax[1,1].set(title="Apple and the market", xlabel="S&P 500 change (%)", ylabel="Apple return (%)")
save(fig,"distributions.png")

fig, ax = plt.subplots(2, 1, figsize=(11, 9))
conditional.T.plot.bar(ax=ax[0], rot=0, color=["#bb5236","#8295ab","#147c76"],
                       title="Mean stock returns by S&P 500 movement, matching months", ylabel="Mean return (%)")
ax[0].legend(title="Market change", ncol=3, fontsize=8)
corr = common.corr()
ax[1].grid(False)
ax[1].imshow(corr, cmap="Blues", vmin=-.3, vmax=1, aspect="auto")
ax[1].set(xticks=range(8), yticks=range(8), xticklabels=stocks, yticklabels=stocks,
          title="Monthly return correlations, matching months")
for i in range(8):
    for j in range(8):
        value = corr.iloc[i,j]
        ax[1].text(j,i,f"{value:.2f}",ha="center",va="center",color="white" if value>.55 else "black")
save(fig,"relationships.png")

# 4. Build one row per observed stock-month. All windows end at the current month.
parts = []
for ticker in stocks:
    p = monthly[ticker].dropna()
    change = r[ticker].loc[p.index]
    benchmark = market.loc[p.index]
    part = pd.DataFrame({"ticker":ticker, "level":p, "sp500":monthly.loc[p.index,"^GSPC"],
                         "nasdaq":monthly.loc[p.index,"^IXIC"]})
    part["quarter"] = p.index.quarter
    part["return_pct"] = change
    part["momentum_3m_pct"] = p.pct_change(3, fill_method=None)*100
    part["volatility_6m"] = change.rolling(6).std()
    part["drawdown_pct"] = (p/p.cummax()-1)*100
    part["trend_gap_pct"] = (p/p.rolling(12).mean()-1)*100
    part["excess_pp"] = change-benchmark
    part["index_spread_pp"] = returns["^IXIC"]-market
    part["market_band"] = state.loc[p.index]
    part["up_months_6m"] = change.gt(0).where(change.notna()).astype(float).rolling(6).sum().astype("Int64")
    part["beta_12m"] = change.rolling(12).cov(benchmark)/benchmark.rolling(12).var()
    parts.append(part)
data = pd.concat(parts).rename_axis("month").reset_index()
# 5. Check types, expected window gaps and identities before saving.
print(data.shape, data.dtypes, data.isna().sum(), data.market_band.value_counts(), sep="\n")
assert not data.duplicated(["month","ticker"]).any()
assert len(data) == monthly[stocks].count().sum()
assert data.market_band.dtype.name == "category"
assert data.quarter.between(1,4).all() and data.drawdown_pct.le(0).all()
assert data.up_months_6m.dropna().between(0,6).all()
assert data.return_pct.dropna().gt(-100).all()
assert data.return_pct.sub(data.excess_pp).sub(data.month.map(market)).abs().max()<1e-9
warmup = {"return_pct":1,"momentum_3m_pct":3,"volatility_6m":6,"trend_gap_pct":11,
          "excess_pp":1,"up_months_6m":6,"beta_12m":12}
for col in data.columns[2:]:
    expected = data.groupby("ticker").cumcount() < warmup.get(col,0)
    if col in ["market_band","index_spread_pp"]:
        expected = data.month.eq(monthly.index[0])
    assert data[col].isna().equals(expected), col
    if col != "market_band":
        assert pd.api.types.is_numeric_dtype(data[col])
        assert data[col].dropna().abs().lt(float("inf")).all()
data.to_csv(root/"processed.csv",index=False)
assert pd.read_csv(root/"processed.csv").shape == data.shape
print("Validation passed")
