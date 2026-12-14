# Crashstack v0.4 — launch candidate

A bilingual daily market check and educational simulator. US (S&P 500) and English are the defaults; Sweden (OMXS30) and Swedish can be selected independently. No accounts, analytics, ads, or external frontend dependencies. Preferences/scenarios stay in browser storage unless shared via an explicit scenario link.

## Quick beta preview
Open `index.html` directly for a simulator preview, or run `python -m http.server 8000` from this folder and visit http://localhost:8000. `market.json` intentionally contains null values. A static beta can be uploaded to Netlify Drop, but that does not activate the scheduled job. The recommended launch path below does.

## Publish with daily automation (GitHub Pages)
1. Create a GitHub repository named `crashstack` with default branch `main`. Upload the contents of this folder, **including the hidden `.github` folder**. GitHub Pages on a public repo is available on GitHub Free; private repo hosting may require a paid plan. Never commit licensed raw history, API keys or secrets. Check Pages terms if monetizing.
2. Go to Settings > Pages > Build and deployment > Source > GitHub Actions. If the first push failed before Pages was enabled, rerun it in Actions.
3. Go to Actions > Publish Crashstack > Run workflow. Once deployed, the Actions deployment or Settings > Pages shows the public URL. The workflow runs on pushes to main, manually, and daily at 05:17 UTC (06:17 CET / 07:17 CEST). Scheduled jobs can be delayed; GitHub may disable inactive public repository schedules.
4. Without licensed data the beta shows NO DATA, not a fictional YES/NO. To enable actual status, configure the provider below. Run the workflow manually to verify both markets, dates, source, and values on the live page.
5. Check the name/domain and applicable data license/attribution, then share the site.

## Configure a licensed provider
Obtain written permission for public display of the relevant benchmark data and derived metrics, including any public artifact/JSON distribution. The site publishes only the closing level, 252-session closing peak, date and attribution, not all historical rows. This does **not** eliminate licensing requirements. Ask the provider whether these exact fields and use case are covered. Enable each market independently.

In Settings > Secrets and variables > Actions, use **Variables** for `US_DISPLAY_AUTHORIZED` / `SE_DISPLAY_AUTHORIZED` (literal `true`, only once permission is secured), `US_SOURCE` / `SE_SOURCE` (provider-required attribution). Choose one adapter per market:

- **CSV feed:** Secrets `US_CSV_URL` / `SE_CSV_URL` (HTTPS), optional `US_CSV_TOKEN` / `SE_CSV_TOKEN` (bearer authentication). The feed must have header `date,close` and at least 252 completed trading sessions, dates YYYY-MM-DD. Provide ~270 sessions. Confirm the exact price index, not ETF/total return series. An HTTPS feed can be supplied by any authorized provider or your own service.
- **Twelve Data adapter:** secret `TWELVE_DATA_API_KEY`; variables `US_TWELVE_SYMBOL`, `SE_TWELVE_SYMBOL` and optional `US_TWELVE_EXCHANGE`, `SE_TWELVE_EXCHANGE`. Obtain the exact price-index symbols and exchange strings from the provider. The adapter verifies the returned symbol and index type, rejects non-index data, and never exposes the key to visitors. Twelve Data supports index time series generally, but coverage, metadata and public display entitlement for these two indexes are not confirmed. No free public display entitlement is assumed. The CSV option is a fallback.

Local authorized CSV test (do not use unlicensed data):

```sh
US_DISPLAY_AUTHORIZED=true US_SOURCE='Your licensed source' \
python scripts/update_market.py --us-csv /path/to/authorized.csv --output /tmp/market.json --require-data
```

`--require-data` exits nonzero when neither market succeeds. The publication workflow instead permits NO DATA for independently unavailable markets to keep the simulator accessible. Errors log only exception types, never keys or response bodies. No API credentials are deployed: only index.html, market.json and .nojekyll are uploaded. For provider issues, inspect the Actions log; if a job itself fails, the previous deployment remains online and its data becomes stale.

Provider references: https://twelvedata.com/indices ; https://twelvedata.com/terms ; https://www.spglobal.com/spdji/en/about-us/data-index-licensing/ ; https://www.nasdaqtrader.com/TraderNews.aspx?id=DN2024-5

## Method and limitations
YES/JA = last completed daily closing value <= 80% of highest close over the most recent 252 available trading sessions (including last close). NO/NEJ otherwise. This is a chosen bear-market threshold, not a universal crash definition. The peak rolls and may fall over time. Current exchange-local calendar date is excluded to avoid unfinished bars, so this is not an intraday tracker. Four-calendar-day staleness and data gap checks are conservative heuristics, not an exchange calendar or independent verification of every missing session. A provider must deliver complete official closing history. Data more than four calendar days old is marked stale; data retrieval failures produce NO DATA for the affected market. The page shows the session date, attribution and UTC data check time.

The 10 equally weighted scenario factors are subjective, thresholds illustrative and uncalibrated. Historical examples (1987, 2000–2002, 2008, 2020) are qualitative US examples, not a backtest or Swedish historical dataset. Swedish CAPE/high-yield/VIX are manual-only. No investment advice or predictive probabilities. NO does not mean safe.

## Tests
`python -m unittest discover -s scripts -p 'test_*.py'` tests snapshot computation, threshold input, rolling window, insufficient/invalid/stale data, duplicate dates, unfinished sessions, market IDs, attribution and empty data. Browser checks use mocked data. Actual provider credentials, market symbol coverage, exchange licensing, remote GitHub Actions, production publication and physical-device tests are not verified.
