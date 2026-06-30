import pandas as pd
import plotly.express as px
import streamlit as st
import yfinance as yf


def compute_top_grower(df, chosen):
    final = {t: df[t].iloc[-1] for t in chosen}
    ticker = max(final, key=final.get)
    return ticker, (final[ticker] - 1) * 100


def compute_most_volatile(df, chosen):
    daily_returns = df[chosen].pct_change(fill_method=None).dropna(how="all")
    std_devs = daily_returns.std()
    valid = std_devs.dropna()
    if valid.empty:
        return chosen[0], 0.0
    ticker = valid.idxmax()
    return ticker, float(std_devs[ticker])


def compute_investment(df, stock, years_back, amount=1000.0):
    max_date = df["date"].max()
    start_date = max_date - pd.DateOffset(years=years_back)
    mask = df["date"] <= start_date
    price_then = df.loc[mask, stock].iloc[-1] if mask.any() else df[stock].iloc[0]
    price_now = df[stock].iloc[-1]
    return amount * (price_now / price_then)


_FACTS = {
    "AAPL": "The original Apple I was priced at $666.66 — Wozniak chose it simply because he liked repeating digits.",
    "MSFT": "Bill Gates dropped out of Harvard at 19 to co-found Microsoft. He later called it one of the easier decisions of his life.",
    "GOOG": "Google's name is a misspelling of \"googol\" — 1 followed by 100 zeros. The typo happened during a domain search and stuck.",
    "AMZN": "Amazon was originally named \"Cadabra\" — as in abracadabra. Jeff Bezos changed it after a lawyer kept mishearing it as \"cadaver.\"",
    "META": "Mark Zuckerberg originally built Facebook as \"FaceMash\" — a site that let Harvard students rate each other's photos. The university shut it down within days.",
    "NFLX": "Netflix's co-founder Reed Hastings got the idea after being charged a $40 late fee for a VHS copy of Apollo 13 at Blockbuster.",
    "NVDA": "Nvidia's founder Jensen Huang co-founded the company in 1993 at a Denny's diner in San Jose — he still wears his signature black leather jacket to every major keynote.",
    "TSLA": "When Tesla went public in 2010, it raised $226 million — the largest IPO by a US automaker since Ford went public in 1956.",
    "AVGO": "Broadcom traces its roots to HP's semiconductor division, spun off in 1999. It has since acquired over 20 companies to become a trillion-dollar chip giant.",
    "JPM": "JPMorgan Chase is the result of over 1,200 mergers spanning two centuries. Its oldest predecessor, the Bank of the Manhattan Company, was founded in 1799 — originally to supply water to New York City.",
    "V": "Visa was founded in 1958 by Bank of America as \"BankAmericard.\" The first cards were mailed unsolicited to 60,000 residents of Fresno, California.",
    "WMT": "Sam Walton flew his own crop-duster plane between stores to check on managers. He opened the first Walmart in Rogers, Arkansas in 1962 and kept prices low by cutting his own travel costs.",
    "LLY": "Eli Lilly was the first company to mass-produce both penicillin and insulin. Its GLP-1 drug Mounjaro became one of the fastest-selling pharmaceuticals in history after its 2022 launch.",
    "UNH": "UnitedHealth Group processes over 1.5 billion insurance claims per year — more transactions than most global stock exchanges handle.",
    "XOM": "ExxonMobil's predecessor Standard Oil was broken up by the US Supreme Court in 1911 for monopoly violations. The breakup created 34 companies, including what would eventually become Chevron, BP America, and ExxonMobil itself.",
    "COST": "Costco's $1.50 hot dog and soda combo has been the same price since 1985. When a CEO once suggested raising it, founder Jim Sinegal reportedly replied: \"If you raise the hot dog, I will kill you.\"",
}

_TICKER_MAP = {
    "AAPL": "AAPL",
    "MSFT": "MSFT",
    "GOOG": "GOOGL",
    "AMZN": "AMZN",
    "META": "META",
    "NFLX": "NFLX",
    "NVDA": "NVDA",
    "TSLA": "TSLA",
    "AVGO": "AVGO",
    "JPM":  "JPM",
    "V":    "V",
    "WMT":  "WMT",
    "LLY":  "LLY",
    "UNH":  "UNH",
    "XOM":  "XOM",
    "COST": "COST",
}

@st.cache_data
def load_data():
    raw = yf.download(
        list(_TICKER_MAP.values()),
        start="2016-01-01",
        end="2026-06-30",
        auto_adjust=True,
        progress=False,
    )
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw
    reverse = {v: k for k, v in _TICKER_MAP.items()}
    close = close.rename(columns=reverse)
    first_valid = close.apply(lambda col: col.dropna().iloc[0] if col.notna().any() else 1.0)
    df = (close / first_valid).reset_index().rename(columns={"Date": "date"})
    df["date"] = pd.to_datetime(df["date"])
    return df


def render_sidebar(df, tickers):
    chosen = st.sidebar.multiselect(
        "Choose stocks", tickers, default=["AAPL", "MSFT", "GOOG"],
        max_selections=6,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("**💰 What if I invested $1,000?**")

    calc_stock = st.sidebar.selectbox("Pick a stock", tickers, key="calc_stock")
    years_back = st.sidebar.slider(
        "How far back?", min_value=1, max_value=10, value=1, step=1, format="%d yr"
    )
    result = compute_investment(df, calc_stock, years_back)
    growth = (result / 1000.0 - 1) * 100
    anchor_year = (df["date"].max() - pd.DateOffset(years=years_back)).year
    label = f"$1,000 invested {years_back} yr{'s' if years_back > 1 else ''} ago ({anchor_year})"
    st.sidebar.markdown(
        f"""
        <div style="background:#1e2a1a;border:1px solid #4a7c59;border-radius:6px;
                    padding:10px;text-align:center;margin-top:8px;">
          <div style="font-size:10px;color:#8ab89a;text-transform:uppercase;
                      letter-spacing:1px;">{label}</div>
          <div style="font-size:24px;font-weight:bold;color:#c8dfc8;
                      font-family:Georgia,serif;">${result:,.0f}</div>
          <div style="font-size:10px;color:#8ab89a;">{growth:+.1f}% return</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    return chosen


def render_summary_metrics(df, chosen):
    cols = st.columns(len(chosen))
    for col, t in zip(cols, chosen):
        growth = (df[t].iloc[-1] - 1) * 100
        col.metric(t, f"{df[t].iloc[-1]:.2f}x", f"{growth:+.1f}%")


def render_insight_row(df, chosen):
    top_ticker, top_pct = compute_top_grower(df, chosen)
    vol_ticker, vol_std = compute_most_volatile(df, chosen)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            f"""
            <div style="background:#e8ede8;border:1px solid #4a7c59;border-radius:8px;
                        padding:12px;display:flex;align-items:center;gap:12px;">
              <span style="font-size:22px;">🏆</span>
              <div>
                <div style="font-size:10px;color:#4a7c59;text-transform:uppercase;
                            letter-spacing:1.5px;">Top Grower</div>
                <div style="font-size:17px;font-weight:bold;color:#2a4a2a;
                            font-family:Georgia,serif;">{top_ticker}</div>
                <div style="font-size:11px;color:#4a7c59;">{top_pct:+.1f}% since Jan 2016</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div style="background:#ede8e8;border:1px solid #8b3a3a;border-radius:8px;
                        padding:12px;display:flex;align-items:center;gap:12px;">
              <span style="font-size:22px;">🎢</span>
              <div>
                <div style="font-size:10px;color:#8b3a3a;text-transform:uppercase;
                            letter-spacing:1.5px;">Most Volatile</div>
                <div style="font-size:17px;font-weight:bold;color:#4a1a1a;
                            font-family:Georgia,serif;">{vol_ticker}</div>
                <div style="font-size:11px;color:#8b3a3a;">
                    &sigma; = {vol_std * 100:.2f}% daily returns</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_chart(df, chosen):
    min_date = df["date"].min().to_pydatetime().date()
    max_date = df["date"].max().to_pydatetime().date()

    date_range = st.slider(
        "Date range",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),
        format="MMM YYYY",
    )
    start, end = date_range
    mask = (df["date"].dt.date >= start) & (df["date"].dt.date <= end)
    df_chart = df.loc[mask].copy()

    for t in chosen:
        df_chart[t] = ((df_chart[t] - 1) * 100).round(2)

    fig = px.line(
        df_chart,
        x="date",
        y=chosen,
        title="Price growth since Jan 2016",
        color_discrete_sequence=[
            "#2c4a6e", "#b8963e", "#4a7c59", "#8b3a3a", "#6b4c8a", "#8a6a3a",
            "#2a7a7a", "#a05020", "#3a5a2a", "#7a3a6a", "#4a6a8a", "#8a4a3a",
            "#5a7a3a", "#3a4a7a", "#7a5a2a", "#2a6a5a",
        ],
        labels={"date": "", "value": "Growth since Jan 2016", "variable": "Stock"},
    )

    fig.update_traces(
        line=dict(width=3),
        hovertemplate="<b>%{fullData.name}</b><br>%{x|%b %d, %Y}<br>%{y:+.1f}%<extra></extra>",
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#a09070",
        line_width=1,
        annotation_text="Jan 2016 baseline",
        annotation_position="bottom right",
        annotation_font_color="#a09070",
        annotation_font_size=10,
    )

    fig.update_layout(
        yaxis_title="Growth since Jan 2016",
        yaxis_ticksuffix="%",
        legend_title_text="Stock",
        hovermode="x unified",
    )

    st.plotly_chart(fig, use_container_width=True)


def main():
    st.set_page_config(page_title="Stock Explorer", layout="wide")
    st.title("📈 Stock Price Explorer")

    df = load_data()
    tickers = [c for c in df.columns if c != "date"]

    chosen = render_sidebar(df, tickers)

    if not chosen:
        st.warning("Pick at least one stock from the sidebar.")
        st.stop()

    st.caption(
        "Prices are indexed to 1.00 at the start, so each line shows growth since Jan 2016."
    )
    fact_stock = st.selectbox(
        "💡 Did you know? Pick a stock:",
        sorted(_FACTS.keys()),
        key="fact_stock",
    )
    st.info(f"**{fact_stock}:** {_FACTS[fact_stock]}")

    render_summary_metrics(df, chosen)
    st.markdown("<br>", unsafe_allow_html=True)
    render_chart(df, chosen)
    st.markdown("<br>", unsafe_allow_html=True)
    render_insight_row(df, tickers)


main()
