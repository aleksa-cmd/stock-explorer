# Stock Price Explorer

An interactive Streamlit app for exploring and comparing historical stock performance of 16 major companies from January 2016 to June 2026.

## Features

- **16 stocks** — Apple, Microsoft, Google, Amazon, Meta, Netflix, Nvidia, Tesla, Broadcom, JPMorgan, Visa, Walmart, Eli Lilly, UnitedHealth, ExxonMobil, Costco
- **Price growth chart** — normalized % growth since Jan 2016, with a date-range zoom slider
- **Top Grower & Most Volatile** — computed across all available stocks
- **$1,000 investment calculator** — choose any stock and a 1–10 year look-back period
- **Did you know?** — a fun fact for each company
- Select up to 6 stocks at once for clean comparison

## Architecture

![Architecture diagram](architecture.png)

## Stack

| Layer | Technology |
|---|---|
| Data | yfinance (16 tickers, 2016–2026) |
| App | Python · Streamlit · Plotly Express |
| Tests | pytest |
| Hosting | Streamlit Community Cloud |
| Version control | GitHub |

## Running locally

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Running tests

```bash
python -m pytest tests/ -v
```
