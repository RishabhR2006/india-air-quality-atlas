# India Air Quality Atlas

The results website of a Big Data Analytics course project: 221.7 million PM2.5 and other pollutant readings from
533 Indian government monitors (OpenAQ, CPCB network), cleaned and analysed with Hadoop HDFS and Apache Spark,
and a LightGBM model that forecasts the next 24 hours of PM2.5 with 90% ranges and Poor-day warnings.

**Live site:** https://rishabhr2006.github.io/india-air-quality-atlas/

| Page | What it shows |
|---|---|
| `/` | Interactive dashboard: station map, city rankings, daily and seasonal cycles, model scores, forecast vs actual per city |
| `/how-it-works.html` | How the pipeline and model work, in plain language |
| `/versions.html` | Every model version, compared |

All numbers are precomputed by the project's Spark pipeline; the site does not run the model.

## Run it as a server

```
pip install -r requirements.txt
python server.py            # http://localhost:8000
```

The server (Flask, served by Waitress) also answers a small read-only JSON API:

| Endpoint | Returns |
|---|---|
| `/api/health` | server status and when the data was built |
| `/api/summary` | headline numbers: data size, cleaning steps, worst and cleanest city, Spark-vs-pandas speed test |
| `/api/cities` | every city with a forecast, and its forecast scorecard |
| `/api/forecast/<city>?days=30` | day by day: actual, forecast, "same as yesterday", 90% range, Poor-day warning |
| `/api/stations?city=<city>` | monitors and their long-run pollutant averages |
| `/api/latest/<city>` | the latest data: today's forecast, the chance of a Poor day, the last 24 hours of readings, and every daily forecast since 22 Sep 2026 |

To host the server online, `render.yaml` sets it up on Render's free plan (New + > Blueprint > this repository).

## Offline copy

```
python make_offline.py India_Air_Quality_Atlas_Website.zip
```

Builds a zip that works without a server: unzip it and double-click `index.html`. Browsers block `fetch()` on
pages opened from disk, so the offline copy puts the two data files into `data.js`, loaded by a plain `<script>`.

## Data

OpenAQ (openaq.org), Indian government reference monitors (CPCB). OpenAQ holds no Indian data for Nov 2022 – Jan 2025.
AQI colours follow India's National AQI breakpoints, applied to averages as a reference, not as official AQI values.

BDA Project · Nakul Diwya Manoj, Rishabh R, Smriti Kaul
