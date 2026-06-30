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


def compute_investment(df, stock, amount=1000.0):
    return amount * df[stock].iloc[-1]


_FACTS = {
    "AAPL": "The original Apple I was priced at $666.66 — Wozniak chose it simply because he liked repeating digits.",
    "MSFT": "Bill Gates dropped out of Harvard at 19 to co-found Microsoft. He later called it one of the easier decisions of his life.",
    "GOOG": "Google's name is a misspelling of \"googol\" — 1 followed by 100 zeros. The typo happened during a domain search and stuck.",
    "AMZN": "Amazon was originally named \"Cadabra\" — as in abracadabra. Jeff Bezos changed it after a lawyer kept mishearing it as \"cadaver.\"",
    "META": "Mark Zuckerberg originally built Facebook as \"FaceMash\" — a site that let Harvard students rate each other's photos. The university shut it down within days.",
    "NFLX": "Netflix's co-founder Reed Hastings got the idea after being charged a $40 late fee for a VHS copy of Apollo 13 at Blockbuster.",
}

_TICKER_MAP = {
    "AAPL": "AAPL",
    "MSFT": "MSFT",
    "GOOG": "GOOGL",
    "AMZN": "AMZN",
    "META": "META",
    "NFLX": "NFLX",
}

@st.cache_data
def load_data():
    raw = yf.download(
        list(_TICKER_MAP.values()),
        start="2018-01-01",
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
        "Choose stocks", tickers, default=["AAPL", "MSFT", "GOOG"]
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("**💰 What if I invested $1,000?**")

    calc_stock = st.sidebar.selectbox("Pick a stock", tickers, key="calc_stock")
    result = compute_investment(df, calc_stock)
    growth = (df[calc_stock].iloc[-1] - 1) * 100
    st.sidebar.markdown(
        f"""
        <div style="background:#1e2a1a;border:1px solid #4a7c59;border-radius:6px;
                    padding:10px;text-align:center;margin-top:8px;">
          <div style="font-size:10px;color:#8ab89a;text-transform:uppercase;
                      letter-spacing:1px;">Today's value</div>
          <div style="font-size:24px;font-weight:bold;color:#c8dfc8;
                      font-family:Georgia,serif;">${result:,.0f}</div>
          <div style="font-size:10px;color:#8ab89a;">{growth:+.1f}% since Jan 2018</div>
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
                <div style="font-size:11px;color:#4a7c59;">{top_pct:+.1f}% since Jan 2018</div>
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

    # Convert to percentage change for the chart only
    for t in chosen:
        df_chart[t] = ((df_chart[t] - 1) * 100).round(2)

    fig = px.line(
        df_chart,
        x="date",
        y=chosen,
        title="Price growth since Jan 2018",
        color_discrete_sequence=["#2c4a6e", "#b8963e", "#4a7c59", "#8b3a3a", "#6b4c8a", "#8a6a3a"],
        labels={"date": "", "value": "Growth since Jan 2018", "variable": "Stock"},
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
        annotation_text="Jan 2018 baseline",
        annotation_position="bottom right",
        annotation_font_color="#a09070",
        annotation_font_size=10,
    )

    fig.update_layout(
        yaxis_title="Growth since Jan 2018",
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
        "Prices are indexed to 1.00 at the start, so each line shows growth since Jan 2018."
    )
    fact_stock = st.selectbox(
        "💡 Did you know? Pick a stock:",
        list(_FACTS.keys()),
        key="fact_stock",
    )
    st.info(f"**{fact_stock}:** {_FACTS[fact_stock]}")

    render_summary_metrics(df, chosen)
    st.markdown("<br>", unsafe_allow_html=True)
    render_insight_row(df, chosen)
    st.markdown("<br>", unsafe_allow_html=True)
    render_chart(df, chosen)


main()
