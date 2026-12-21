# How closely did eight stocks move with the US market?

This project examines monthly price changes, unusual movements and co-movement. It also builds a table for comparing each stock with its recent history and two market benchmarks.

## Run the project
 
Open Stock_EDA.ipynb in Jupyter and run all cells with Stocks.csv in the same directory. The following instructions run the equivalent script.

Use Python 3.12. Extract the entire folder, open PowerShell inside it and run the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analysis.py
```

On macOS or Linux use python3.12 to create the environment and .venv/bin/python for the last two commands. The script prints statistics and should end with **Validation passed**. It regenerates processed.csv and both PNG charts alongside the script. No data download is necessary.

## 1. Source and structure

[Matplotlib stock example](https://matplotlib.org/3.8.0/gallery/showcase/stock_prices.html) · [Original sample file](https://github.com/matplotlib/matplotlib/blob/v3.8.0/lib/matplotlib/mpl-data/sample_data/Stocks.csv). The bundled Stocks.csv credits Yahoo Finance on its first line. Pandas skips that comment. The included copy is the input for all results.

Date labels the observation. IBM, AAPL (Apple), MSFT (Microsoft), XRX (Xerox), AMZN (Amazon), DELL, GOOGL (Alphabet) and ADBE (Adobe) are stock price series. ^GSPC and ^IXIC are S&P 500 and Nasdaq Composite index levels. Percentage changes allow comparisons across different scales.

| Stage | Rows | Columns | Unit |
|---|---:|---:|---|
| Input | 524 | 11 | Dated record |
| Clean monthly table | 390 | 11 | Month including date key |
| processed.csv | 2,535 | 16 | Observed stock in a month |

The input occupied 72,968 bytes in the test run including the index. Memory depends on the Python environment.

## 2. Cleaning decisions

- There were no exact duplicate rows, invalid dates, nonnumeric price strings or nonpositive observed levels. Convert Date from text and check normalized ticker labels for collisions. The input has no free-text categories.
- Remove 133 rows missing all ten levels. June 1 and June 28, 2022 have identical levels across all series. Keep one June observation to avoid adding a false zero return.
- Of 390 months, Amazon lacks the first 89, Alphabet 176 and Dell 320. No internal gaps remain. Preserve those differences in coverage. Filling earlier prices would invent history. Reshape the eight stock columns into rows and attach both benchmarks by month.
- Flag changes outside each stock's first and third quartiles extended by 1.5 times its interquartile range. Keep the extremes because size alone does not prove a recording error. The matched box plots use a shorter period than the full-history outlier counts.

## 3. Results

![Coverage, market histogram, stock box plots and scatter plot](distributions.png)

Full-history results use available observations for each series.

1. Five stocks cover all 390 months. Dell covers only 70, limiting a comparison of all eight to 69 monthly changes.
2. The S&P 500 fell 16.94% in October 2008, a larger absolute move than its largest rise of 12.68% in April 2020.
3. In 156 of 389 months (40.1%), the S&P 500 moved more than −2% and at most +2%. This was the most frequent band.
4. Apple fell 57.74% in September 2000, the largest one-month fall among the eight stocks.
5. Adobe's monthly standard deviation was 12.90 percentage points versus IBM's 7.65 over the same history. Adobe's changes were more dispersed.
6. Xerox had 24 unusually large changes by the IQR rule versus Apple's nine. A stock with the deepest single fall need not have the most flagged months.
7. Monthly changes in the two indices had a Pearson correlation of 0.85. They often moved together but differed in magnitude.

![Conditional means by market band and stock correlations](relationships.png)

For the following comparisons every stock uses October 2016 through June 2022.

8. Apple averaged 2.76% per month versus IBM's 0.53%. These arithmetic means do not measure compounded growth.
9. Microsoft gained in 50 of 69 months (72.5%), compared with 31 (44.9%) for Xerox.
10. Microsoft and Adobe had the strongest pairwise correlation (0.78). Xerox and Dell had the weakest (0.16).
11. Apple averaged −6.55% in the 14 months when the market fell at least 2%, versus +7.88% in the 30 months when it rose more than 2%.
12. In the 25 middle-band months, Dell averaged +3.54% versus IBM's +0.37%. Similar market conditions still left substantial differences across stocks.

## 4. Engineered features

The five base fields are month, ticker, level, sp500 and nasdaq. Each feature uses information through the labelled month. A percentage change is 100 × (current / earlier − 1).

| Feature | Calculation | Purpose |
|---|---|---|
| quarter | Calendar quarter 1–4 | Compare seasonal patterns |
| return_pct | One-month change | Compare stock movements |
| momentum_3m_pct | Change from three months earlier | Measure medium-term direction |
| volatility_6m | Sample standard deviation of six monthly returns | Measure recent variability |
| drawdown_pct | Change from highest observed level so far | Measure distance below a peak |
| trend_gap_pct | Change relative to trailing 12-level mean | Compare current price with recent trend |
| excess_pp | Stock return minus S&P change in percentage points | Isolate relative performance |
| index_spread_pp | Nasdaq change minus S&P change in points | Compare benchmarks |
| market_band | S&P change ≤ −2%, (−2%, 2%], or > 2% | Compare conditions using fixed thresholds |
| up_months_6m | Positive changes in six months | Measure consistency of gains |
| beta_12m | Trailing 12-return covariance with S&P divided by S&P variance | Estimate market sensitivity |

For example, IBM moved from 10.9704 to 11.5544 in February 1990, a 5.32% increase. The S&P rose 0.85%, leaving IBM ahead by 4.47 percentage points.

## 5. Validation and conclusion

The script checks unique stock-month keys, numeric types, finite values, bounds, expected gaps, benchmark arithmetic and the exported dimensions. The first return per stock is unknown. Twelve returns require thirteen levels, so beta has 96 blanks across eight stocks. January 1990 has no previous benchmark level, leaving five stock rows without a market band or index spread. Missing history remains blank instead of being treated as zero.

The sample covers selected companies and ends in June 2022, potentially a partial month. The file does not fully document price adjustments. Results describe changes in supplied levels. Correlations do not establish causes, and the market cutoffs are analytical choices. For forecasting, use these features only after the current month closes, predict a later period, split by time across all tickers and fit preprocessing on training months alone. Full-sample outlier flags are descriptive only.

The strongest shared movements appeared in specific pairs such as Microsoft and Adobe. Comparing common months kept unequal coverage from distorting the comparison. The new table separates the size of a gain, how consistently it occurred and how much exceeded the market, questions that raw price levels alone cannot answer.
