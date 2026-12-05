import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="AI Semiconductor Tracker",
    page_icon="📈",
    layout="wide",
)

COMPANIES = {
    "NVDA": "NVIDIA",
    "TSM": "TSMC",
    "AVGO": "Broadcom",
    "ANET": "Arista Networks",
}

st.title("📈 AI Semiconductor Tracker")
st.caption("Open-source dashboard for tracking four companies in the AI infrastructure ecosystem.")

st.info(
    "Educational project only. Market data may be delayed, incomplete, or unavailable. "
    "This dashboard is not investment advice."
)

@st.cache_data(ttl=900, show_spinner=False)
def load_history(tickers, period):
    data = yf.download(
        tickers=list(tickers),
        period=period,
        interval="1d",
        auto_adjust=True,
        progress=False,
        group_by="ticker",
        threads=True,
    )
    return data

@st.cache_data(ttl=900, show_spinner=False)
def load_company_info(ticker):
    return yf.Ticker(ticker).info

period_label = st.sidebar.selectbox(
    "Historical period",
    ["1 month", "3 months", "6 months", "1 year", "2 years", "5 years"],
    index=3,
)
period_map = {
    "1 month": "1mo",
    "3 months": "3mo",
    "6 months": "6mo",
    "1 year": "1y",
    "2 years": "2y",
    "5 years": "5y",
}
period = period_map[period_label]

with st.spinner("Loading market data..."):
    try:
        history = load_history(tuple(COMPANIES.keys()), period)
    except Exception as exc:
        st.error(f"Could not retrieve market data: {exc}")
        st.stop()

if history is None or history.empty:
    st.error("No market data was returned. Please try again later.")
    st.stop()

latest_prices = {}
daily_changes = {}
for ticker in COMPANIES:
    try:
        close = history[ticker]["Close"].dropna()
        if len(close) >= 2:
            latest_prices[ticker] = float(close.iloc[-1])
            daily_changes[ticker] = (float(close.iloc[-1]) / float(close.iloc[-2]) - 1) * 100
    except (KeyError, TypeError):
        continue

st.subheader("Market snapshot")
cols = st.columns(4)
for col, ticker in zip(cols, COMPANIES):
    with col:
        if ticker in latest_prices:
            col.metric(
                label=f"{COMPANIES[ticker]} ({ticker})",
                value=f"${latest_prices[ticker]:,.2f}",
                delta=f"{daily_changes[ticker]:+.2f}%",
            )
        else:
            col.metric(label=f"{COMPANIES[ticker]} ({ticker})", value="Unavailable")

st.caption(f"Latest available observation in the selected dataset. Displayed in USD.")

st.subheader("Performance comparison")
normalized = pd.DataFrame(index=history.index)
for ticker in COMPANIES:
    try:
        series = history[ticker]["Close"].dropna()
        if not series.empty:
            normalized[ticker] = (series / series.iloc[0]) * 100
    except (KeyError, TypeError):
        pass

if not normalized.empty:
    chart_data = normalized.reset_index().melt(
        id_vars=normalized.index.name or "Date",
        var_name="Ticker",
        value_name="Indexed value",
    )
    date_column = normalized.index.name or "Date"
    fig = px.line(
        chart_data,
        x=date_column,
        y="Indexed value",
        color="Ticker",
        title="Indexed performance (first observation = 100)",
        labels={"Indexed value": "Index (100 = starting point)"},
    )
    fig.update_layout(legend_title_text="Company", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("Not enough historical data to draw the comparison chart.")

st.subheader("Company information")
for ticker, company in COMPANIES.items():
    with st.expander(f"{company} — {ticker}"):
        try:
            info = load_company_info(ticker)
            left, right = st.columns(2)
            left.write(f"**Sector:** {info.get('sector', 'Not available')}")
            left.write(f"**Industry:** {info.get('industry', 'Not available')}")
            right.write(f"**Market capitalization:** {info.get('marketCap', 'Not available')}")
            right.write(f"**Website:** {info.get('website', 'Not available')}")
            summary = info.get("longBusinessSummary")
            if summary:
                st.write(summary)
        except Exception:
            st.warning("Company profile data is currently unavailable.")

st.divider()
st.caption(
    "Data provider: Yahoo Finance via yfinance. Data availability and terms may change. "
    "This project is independent and is not affiliated with the companies displayed."
)
