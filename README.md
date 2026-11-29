# Dubai property market, 2015 to 2026

Every Dubai Land Department (DLD) property sale since 2015, cleaned and analysed in Python, with an interactive dashboard: **[alikhan-1301.github.io/dubai-real-estate](https://alikhan-1301.github.io/dubai-real-estate/)**

## Results

The last 12 months run to 26 November 2026, compared with the 12 months before.

- **Activity has cooled; prices have not.** Sales fell 22.6% to 159,256, and value fell 24% to AED 453bn. The median apartment still costs AED 18,823 per m², up 1.6%. DLD's own published totals confirm the slowdown: 38,264 sales in Q2 2026 against 53,244 in Q2 2025.
- **Off-plan dominates.** 68% of sales were off-plan, up from 63%.
- **Prices are up sharply since 2019.** The median ready apartment rose from AED 9,618 to AED 15,971 per m² (+66%), and the median ready villa from AED 6,454 to AED 15,939 (+147%).
- **The busiest areas are affordable, off-plan suburbs.** Dubai World Central (DLD area Madinat Al Mataar, 15,941 sales), Jumeirah Village Circle (Al Barsha South Fourth, 10,932), Majan and Dubailand Residence Complex (Wadi Al Safa 3 and 5) lead on volume. Business Bay is the busiest established district.
- **Cheaper and faster-rising areas** are the "affordable growth" quadrant of the dashboard: apartment prices below the median area (about AED 18,600 per m²) that have risen more than the median area (+56%) since 2022. The busiest of these are Dubai World Central (+154%), Majan (+80%) and Jumeirah Village Circle (+58%). See the caveat on growth below.
- **What a bedroom costs.** A studio sells for a median AED 686,000 (36 m²), a one-bedroom for AED 1.25M and a two-bedroom for AED 2.2M. One-bedrooms are the cheapest per m² (AED 17,719); larger homes cost more per m², not less.

![Monthly sales](results/charts/monthly_sales.png)
![Apartment price trend](results/charts/unit_price_trend.png)
![Price level against growth](results/charts/area_quadrant.png)

## The dashboard

- **Monthly sales,** stacked off-plan and ready, filterable by property type and registration, as a count or AED value
- **Quarterly median price per m²** for apartments and villas, ready against off-plan
- **A sortable, searchable table of 56 areas** with sales, value, prices per m², off-plan share, one-year and since-2022 price change. DLD's official area names come with the project most buyers there bought into, so "Al Barsha South Fourth" shows as Jumeirah Village Circle.
- **An area explorer:** pick any area to chart its apartment price per m² against all of Dubai since 2019
- **A price level against growth bubble chart,** bedroom prices and the busiest master projects

All the analysis is in Python. The page's JavaScript only draws the numbers that `analysis.py` exports to `dashboard-data.js`.

## Cleaning

| Step | Rows left |
|---|---|
| All transactions in the export | 1,825,513 |
| Sales only (mortgages and gifts removed) | 1,394,670 |
| Market sales only (developer and lease-to-own registrations removed) | 1,324,086 |
| 1 January 2015 onwards (also drops mistyped dates such as the year 1416) | 1,024,696 |
| Price at least AED 10,000 | 1,024,451 |
| Price per m² inside the 0.5th to 99.5th percentile of its property type | 1,014,201 |

The transaction IDs are unique across both export files, so no duplicates needed removing.

## Checked against DLD's published totals

DLD also publishes quarterly sales totals. Yearly sales counts:

| Year | DLD published | This export | Gap |
|---|---|---|---|
| 2019 | 40,265 | 36,981 | −8.2% |
| 2020 | 35,315 | 33,427 | −5.3% |
| 2021 | 61,169 | 59,728 | −2.4% |
| 2022 | 97,705 | 95,775 | −2.0% |
| 2023 | 127,612 | 131,993 | +3.4% |
| 2025 | 158,353 | 214,449 | +35.4% |
| 2026 (to date) | 123,741 | 144,931 | +17.1% |

The two agree within 8% until 2023. From 2025 the export holds more sales than the published table. The extra rows are mostly off-plan pre-registrations, which the published table appears to count differently. That gap isn't resolved here, so read volumes from 2025 onwards as trends, not official totals. DLD's table has no 2024 rows.

## Caveats

- **Growth by area mixes two effects:** existing homes getting dearer, and newer, pricier projects launching in the same area. In mostly off-plan areas such as Dubai World Central (92% off-plan), much of the rise is the second. A repeat-sales index, tracking the same unit over time, would separate them.
- **Prices are medians per m² of registered area,** in nominal AED, not adjusted for inflation, size or finishing.
- **The current month is partial** (to 26 November 2026) and is left out of the monthly chart.
- **"Area" means DLD's official land area,** which can cover several marketed communities.

## Run it

1. Download "Real Estate Transactions" as CSV from [data.dubai](https://data.dubai/en/l/470061). It needs a free account and comes as two files of about 560 MB each.
2. Put the `transactions_*.csv` parts in `data/raw/`, along with DLD's quarterly totals saved as `data/raw/Real_Estate_Transactions_quarterly.csv`.
3. Run:

```bash
pip install -r requirements.txt
python load_data.py   # reads the CSV parts into data/transactions.pkl
python analysis.py    # cleans, analyses, checks, writes dashboard-data.js and results/
```

`analysis.py` stops if a check fails: monthly counts must add up to all cleaned sales, the median price per m² must be plausible, and every quarterly median must be positive.

## Files

- `load_data.py`: loads the DLD export
- `analysis.py`: cleaning, analysis, checks, dashboard data and charts
- `index.html`, `dashboard-data.js`: the dashboard
- `results/`: the area, bedroom, project, cleaning and cross-check tables as CSV, plus the charts

## Data

Dubai Land Department, *Real Estate Transactions*, published on data.dubai by Digital Dubai, downloaded November 2026. The raw files aren't stored in this repo.

Analysis by [Ali Khan](https://alikhan-1301.github.io).
