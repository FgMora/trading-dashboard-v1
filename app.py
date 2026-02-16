import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import datetime
import json
import os
import time

# Import internal modules
import data_engine
import finance_logic

# Page Config
st.set_page_config(
    page_title="Trading Dashboard V8.0",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS Styling ---
st.markdown("""
<style>
    .metric-card {
        background-color: #1e1e1e;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #333;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    .stApp {
        background-color: #0e1117;
    }
    h1, h2, h3 {
        color: #f0f2f6;
    }
    .stDataFrame {
       border: 1px solid #333;
    }
</style>
""", unsafe_allow_html=True)

# --- CONSTANTS & DEFAULTS ---
WATCHLIST_FILE = "watchlists.json"
DEFAULT_WATCHLISTS = {
    "Tech NASDAQ": ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"],
    "Lusso EU": ["MC.PA", "KER.PA", "RMS.PA", "RACE.MI"],
    "Banking US": ["JPM", "BAC", "WFC", "C"],
    "Banking EU": ["ISP.MI", "UCG.MI", "BNP.PA", "DBK.DE"],
    "Agricoltura": ["DE", "CNH", "ADM", "BG"]
}

# --- PERSISTENCE FUNCTIONS ---
def load_watchlists():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r") as f:
                return json.load(f)
        except:
            return DEFAULT_WATCHLISTS
    return DEFAULT_WATCHLISTS

def save_watchlists(wl_data):
    with open(WATCHLIST_FILE, "w") as f:
        json.dump(wl_data, f)

# --- INITIALIZE SESSION STATE ---
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = pd.DataFrame(columns=['Ticker', 'Acq_Price', 'Quantity', 'Date', 'Type'])

if 'watchlists' not in st.session_state:
    st.session_state.watchlists = load_watchlists()

# Initialize Settings in Session State if not present
if "active_indicators" not in st.session_state:
    st.session_state.active_indicators = ["RSI", "MACD", "Bollinger Bands"]
if "ma_fast" not in st.session_state: st.session_state.ma_fast = 20
if "ma_medium" not in st.session_state: st.session_state.ma_medium = 50
if "ma_slow" not in st.session_state: st.session_state.ma_slow = 200
if "macd_fast" not in st.session_state: st.session_state.macd_fast = 12
if "macd_slow" not in st.session_state: st.session_state.macd_slow = 26
if "macd_signal" not in st.session_state: st.session_state.macd_signal = 9
if "rsi_period" not in st.session_state: st.session_state.rsi_period = 14
if "bb_period" not in st.session_state: st.session_state.bb_period = 20
if "bb_std" not in st.session_state: st.session_state.bb_std = 2.0

# --- SIDEBAR & NAVIGATION ---
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", [
    "Dashboard / Watchlist", 
    "Market Scanner",
    "Il Mio Portfolio", 
    "Bilanciamento & Momentum",
    "Indici & Mercati",
    "Cambi & Asset Class",
    "Settings"
])

st.sidebar.markdown("---")
st.sidebar.caption("Trading Dashboard V8.0")


# --- PAGE: SETTINGS ---
if page == "Settings":
    st.title("⚙️ Impostazioni App")
    
    st.subheader("Indicatori Attivi")
    st.session_state.active_indicators = st.multiselect(
        "Seleziona Indicatori da visualizzare", 
        ["RSI", "MACD", "Bollinger Bands", "EMA 50", "EMA 200", "Stochastic", "Parabolic SAR"],
        default=st.session_state.active_indicators,
        key="widget_active_indicators"
    )
    
    st.subheader("Parametri di Calcolo")
    c1, c2 = st.columns(2)
    
    with c1:
        st.write("MEDIE MOBILI (EMA)")
        st.session_state.ma_fast = st.number_input("Fast EMA", value=st.session_state.ma_fast, min_value=1)
        st.session_state.ma_medium = st.number_input("Medium EMA", value=st.session_state.ma_medium, min_value=1)
        st.session_state.ma_slow = st.number_input("Slow EMA", value=st.session_state.ma_slow, min_value=1)
        
        st.write("RSI")
        st.session_state.rsi_period = st.number_input("RSI Period", value=st.session_state.rsi_period, min_value=1)

    with c2:
        st.write("MACD")
        st.session_state.macd_fast = st.number_input("Fast Period", value=st.session_state.macd_fast, min_value=1)
        st.session_state.macd_slow = st.number_input("Slow Period", value=st.session_state.macd_slow, min_value=1)
        st.session_state.macd_signal = st.number_input("Signal Period", value=st.session_state.macd_signal, min_value=1)
        
        st.write("BOLLINGER BANDS")
        st.session_state.bb_period = st.number_input("BB Period", value=st.session_state.bb_period, min_value=1)
        st.session_state.bb_std = st.number_input("BB Std Dev", value=st.session_state.bb_std, min_value=0.1, step=0.1)


# --- PAGE: DASHBOARD / WATCHLIST ANALYSIS ---
elif page == "Dashboard / Watchlist":
    # Top Bar Controls
    with st.container():
        c1, c2, c3, c4, c5 = st.columns([2, 2, 1, 1, 1])
        
        # Watchlist Categories
        categories = list(st.session_state.watchlists.keys())
        category = c1.selectbox("Category", categories)
        current_tickers = st.session_state.watchlists[category]
        
        # Ticker Select
        selected_ticker = c2.selectbox("Ticker", current_tickers)
        
        # Timeframe
        timeframe = c3.selectbox("Timeframe", ["1D", "1W", "1M"], index=0)
        period = c4.selectbox("History", ["1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
        
        # Add Ticker Popover
        with c5.popover("Add Ticker"):
             new_ticker = st.text_input("Ticker Symbol").upper()
             if st.button("Add"):
                if new_ticker and new_ticker not in st.session_state.watchlists[category]:
                    st.session_state.watchlists[category].append(new_ticker)
                    save_watchlists(st.session_state.watchlists)
                    st.success(f"Added {new_ticker}")
                    st.rerun()

    # Map Timeframe
    if timeframe == "1D":
        interval = "1d"
        annual_factor = 252
    elif timeframe == "1W":
        interval = "1wk"
        annual_factor = 52
    elif timeframe == "1M":
        interval = "1mo"
        annual_factor = 12
    else:
        interval = "1d"
        annual_factor = 252
    
    # Currency setup
    base_currency = "EUR" if "EU" in category or ".MI" in selected_ticker or ".PA" in selected_ticker or ".DE" in selected_ticker else "USD"
    
    st.title(f"{selected_ticker} Analysis 🚀")

    # Fetch Data
    with st.spinner('Loading data...'):
        data_dict = data_engine.get_data([selected_ticker], period=period, interval=interval)
        if selected_ticker in data_dict:
            df = data_dict[selected_ticker]
            info = data_engine.get_ticker_info(selected_ticker)
        else:
            st.error("Could not fetch price data.")
            st.stop()
            
    # --- FUNDAMENTALS ---
    st.subheader("📊 Fundamental Snapshot")
    f_col1, f_col2, f_col3, f_col4 = st.columns(4)
    with f_col1: st.metric("P/E Ratio", f"{info.get('trailingPE', 'N/A')}")
    with f_col2: st.metric("Debt/Equity", f"{info.get('debtToEquity', 'N/A')}")
    with f_col3: 
        fcf = info.get('freeCashflow', 'N/A')
        st.metric("Free Cash Flow", f"{fcf:,}" if isinstance(fcf, (int, float)) else "N/A")
    with f_col4: 
        rev_growth = info.get('revenueGrowth', 'N/A')
        st.metric("Revenue Growth (YoY)", f"{rev_growth*100:.2f}%" if isinstance(rev_growth, float) else "N/A")

    # --- STATS ---
    st.subheader("📈 Statistical Risk Metrics")
    volatility = finance_logic.calculate_volatility(df['Close'], window=annual_factor)
    sharpe = finance_logic.calculate_sharpe_ratio(df['Close'], window=annual_factor)
    s_col1, s_col2, s_col3 = st.columns(3)
    
    vol_label = f"Volatility ({timeframe} Annualized)" if timeframe != "1D" else "Annualized Volatility"
        
    with s_col1: st.metric(vol_label, f"{volatility*100:.2f}%")
    with s_col2: st.metric("Sharpe Ratio", f"{sharpe:.2f}")
    with s_col3: st.metric("Beta (vs SP500)", f"{info.get('beta', 'N/A')}")

    # --- CHART WITH INDICATORS ---
    st.subheader("📉 Technical Analysis")
    
    # Retrieve Params from Session State
    ma_fast = st.session_state.ma_fast
    ma_medium = st.session_state.ma_medium
    ma_slow = st.session_state.ma_slow
    rsi_period = st.session_state.rsi_period
    macd_fast = st.session_state.macd_fast
    macd_slow = st.session_state.macd_slow
    macd_signal = st.session_state.macd_signal
    bb_period = st.session_state.bb_period
    bb_std = st.session_state.bb_std
    active_indicators = st.session_state.active_indicators

    # Calculate Always-on Indicators (SMAs)
    df[f'EMA_{ma_medium}'] = finance_logic.calculate_ema(df['Close'], ma_medium)
    df[f'EMA_{ma_slow}'] = finance_logic.calculate_ema(df['Close'], ma_slow)
    if f'EMA_{ma_fast}' not in df.columns: 
         df[f'EMA_{ma_fast}'] = finance_logic.calculate_ema(df['Close'], ma_fast)
    
    # Calculate Indicators based on selection
    if "RSI" in active_indicators:
        df['RSI'] = finance_logic.calculate_rsi(df['Close'], period=rsi_period)
    if "MACD" in active_indicators:
        macd_data = finance_logic.calculate_macd(df['Close'], fast=macd_fast, slow=macd_slow, signal=macd_signal)
        df = df.join(macd_data)
    if "Bollinger Bands" in active_indicators:
        df['BB_Upper'], df['BB_Lower'] = finance_logic.calculate_bollinger_bands(df['Close'], window=bb_period, num_std=bb_std)
    if "EMA 50" in active_indicators: # Using configured medium
        df['EMA_50'] = finance_logic.calculate_ema(df['Close'], ma_medium)
    if "EMA 200" in active_indicators: # Using configured slow
        df['EMA_200'] = finance_logic.calculate_ema(df['Close'], ma_slow)
    if "Stochastic" in active_indicators:
        df['Stoch_K'], df['Stoch_D'] = finance_logic.calculate_stochastic(df)
    if "Parabolic SAR" in active_indicators:
        df['SAR'] = finance_logic.calculate_parabolic_sar(df)
        
    # Plotting
    rows = 1
    row_heights = [0.6]
    subplot_titles = ["Price Action"]
    
    if "RSI" in active_indicators:
        rows += 1; row_heights.append(0.2); subplot_titles.append("RSI")
    if "MACD" in active_indicators:
        rows += 1; row_heights.append(0.2); subplot_titles.append("MACD")
    if "Stochastic" in active_indicators:
        rows += 1; row_heights.append(0.2); subplot_titles.append("Stochastic")
        
    total_h = sum(row_heights)
    row_heights = [h/total_h for h in row_heights]
    
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=row_heights, subplot_titles=subplot_titles)
    
    # Main Price Chart
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name=selected_ticker), row=1, col=1)
    
    # Always-on SMAs
    fig.add_trace(go.Scatter(x=df.index, y=df[f'EMA_{ma_medium}'], line=dict(color='orange', width=1), name=f'EMA {ma_medium}'), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df[f'EMA_{ma_slow}'], line=dict(color='blue', width=1), name=f'EMA {ma_slow}'), row=1, col=1)
    
    if "Bollinger Bands" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], line=dict(color='gray', width=1, dash='dash'), name=f'BB Upper ({bb_period}, {bb_std})'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['BB_Lower'], line=dict(color='gray', width=1, dash='dash'), name='BB Lower', fill='tonexty'), row=1, col=1)
    
    if "EMA 50" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['EMA_50'], line=dict(color='orange', width=1, dash='dot'), name=f'EMA {ma_medium} (Sel)'), row=1, col=1)
    if "EMA 200" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['EMA_200'], line=dict(color='blue', width=1, dash='dot'), name=f'EMA {ma_slow} (Sel)'), row=1, col=1)
    if "Parabolic SAR" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['SAR'], mode='markers', marker=dict(color='white', size=4), name='SAR'), row=1, col=1)
        
    current_row = 2
    if "RSI" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name=f'RSI ({rsi_period})', line=dict(color='purple')), row=current_row, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=current_row, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=current_row, col=1)
        current_row += 1
        
    if "MACD" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], name=f'MACD ({macd_fast},{macd_slow})', line=dict(color='blue')), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['MACD_Signal'], name=f'Signal ({macd_signal})', line=dict(color='orange')), row=current_row, col=1)
        fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], name='Hist'), row=current_row, col=1)
        current_row += 1

    if "Stochastic" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['Stoch_K'], name='Stoch %K', line=dict(color='cyan')), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['Stoch_D'], name='Stoch %D', line=dict(color='magenta')), row=current_row, col=1)
        fig.add_hline(y=80, line_dash="dash", line_color="red", row=current_row, col=1)
        fig.add_hline(y=20, line_dash="dash", line_color="green", row=current_row, col=1)
        current_row += 1
        
    fig.update_layout(height=900, template="plotly_dark", showlegend=False)
    fig.update_xaxes(rangeslider_visible=False)
    st.plotly_chart(fig, width='stretch')


# --- PAGE: MARKET SCANNER ---
elif page == "Market Scanner":
    st.title("🛰️ Market Scanner & Trend")
    
    # Top Bar: Controls & Status
    c_scan1, c_scan2, c_scan3 = st.columns([2, 1, 1])
    scan_period = c_scan1.selectbox("Orizzonte Temporale Scanner", ["1mo", "3mo", "6mo", "1y"], index=1)
    
    update_time = datetime.datetime.now().strftime("%H:%M:%S")
    c_scan3.markdown(f"**🕒 Last Updated:** `{update_time}`")
    
    # Gather Tickers
    scan_tickers = []
    for wl in st.session_state.watchlists.values():
        scan_tickers.extend(wl)
    scan_tickers.extend(st.session_state.portfolio['Ticker'].tolist())
    scan_tickers = list(set(scan_tickers))
    
    if scan_tickers:
        with st.spinner(f"Aggiornamento indicatori e trend per {len(scan_tickers)} asset..."):
            # Fetch Data
            scan_data = data_engine.get_data(scan_tickers, period=scan_period, interval="1d")
            
            scanner_rows = []
            for ticker, df in scan_data.items():
                if df.empty or len(df) < 30: continue
                
                # Calculations
                # RSI
                rsi = finance_logic.calculate_rsi(df['Close'], period=st.session_state.rsi_period)
                
                # MACD
                macd_df = finance_logic.calculate_macd(df['Close'], fast=st.session_state.macd_fast, slow=st.session_state.macd_slow, signal=st.session_state.macd_signal)
                
                # MACD Logic
                if len(macd_df) >= 15:
                    m_line = macd_df['MACD']
                    s_line = macd_df['MACD_Signal']
                    h_line = macd_df['MACD_Hist']
                    
                    macd_bullish = all(m_line.iloc[-i] > s_line.iloc[-i] for i in range(1, 4))
                    macd_hist_trend = h_line.tail(15).tolist() # For Bar Chart
                else:
                    macd_bullish = False
                    macd_hist_trend = []
                
                # SMAs & Golden Cross
                # Use configured MAs
                real_sma_fast = df['Close'].rolling(window=st.session_state.ma_medium).mean()
                real_sma_slow = df['Close'].rolling(window=st.session_state.ma_slow).mean()
                
                if len(real_sma_slow) > 0 and not pd.isna(real_sma_slow.iloc[-1]):
                    golden_cross = real_sma_fast.iloc[-1] > real_sma_slow.iloc[-1]
                else:
                    golden_cross = False
                    
                # SAR
                sar = finance_logic.calculate_parabolic_sar(df)
                sar_status = "Bearish" if df['Close'].iloc[-1] < sar.iloc[-1] else "Bullish"
                
                # Sparklines
                spark_lookback = 30
                price_trend = df['Close'].tail(spark_lookback).tolist()
                rsi_trend = rsi.tail(spark_lookback).tolist()
                vol_trend = df['Volume'].tail(spark_lookback).tolist()
                
                scanner_rows.append({
                    "Ticker": ticker,
                    "Price": df['Close'].iloc[-1],
                    "Trend (30D)": price_trend,
                    "RSI": rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 0,
                    "RSI Trend": rsi_trend,
                    "MACD Hist": macd_hist_trend,
                    "MACD Signal": "🟢" if macd_bullish else "🔴",
                    "Golden Cross": "⭐" if golden_cross else "Running",
                    "SAR Status": sar_status,
                    "Volume": vol_trend
                })
                
            scan_df = pd.DataFrame(scanner_rows)
            
            if not scan_df.empty:
                st.dataframe(
                    scan_df,
                    column_config={
                        "Ticker": st.column_config.TextColumn("Ticker", width="small"),
                        "Price": st.column_config.NumberColumn("Price", format="%.2f"),
                        "Trend (30D)": st.column_config.LineChartColumn(
                            "Price Trend", y_min=0, y_max=None
                        ),
                        "RSI": st.column_config.NumberColumn("RSI", format="%.0f"),
                        "RSI Trend": st.column_config.LineChartColumn(
                            "RSI Trend", y_min=0, y_max=100
                        ),
                        "MACD Hist": st.column_config.BarChartColumn(
                            "Momentum (MACD)", y_min=None, y_max=None
                        ),
                        "Volume": st.column_config.BarChartColumn(
                            "Volume", y_min=0
                        )
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=650
                )
            else:
                st.info("No sufficient data available.")

    st.divider()
    st.caption("🔍 **Legenda Tecnica**")
    l1, l2, l3 = st.columns(3)
    with l1:
        st.markdown("**MACD**")
        st.markdown("- **Barre**: Istogramma MACD (Distanza tra MACD e Signal). Barre sopra lo 0 indicano momentum positivo.")
        st.markdown("- 🟢 / 🔴: Indica se la linea MACD è sopra (Bullish) o sotto (Bearish/Neutral) la Signal Line.")
    with l2:
        st.markdown("**Golden Cross**")
        st.markdown("- ⭐: `SMA 50` > `SMA 200` (Trend Rialzista di Lungo Periodo).")
        st.markdown("- **Running**: Medie non incrociate o trend non confermato.")
    with l3:
        st.markdown("**SAR & Trend**")
        st.markdown("- **Bullish**: Prezzo sopra i punti SAR.")
        st.markdown("- **Trend (30D)**: Andamento grafico ultimi 30 giorni.")


# --- PAGE: PORTFOLIO ---
elif page == "Il Mio Portfolio":
    st.title("💼 Il Mio Portfolio")
    with st.expander("➕ Aggiungi Posizione", expanded=True):
        with st.form("portfolio_form"):
            c1, c2, c3, c4 = st.columns(4)
            p_ticker = c1.text_input("Ticker").upper()
            p_price = c2.number_input("Prezzo Acquisto", min_value=0.0, step=0.01)
            p_qty = c3.number_input("Quantità", min_value=0.0, step=1.0)
            p_date = c4.date_input("Data Acquisto", datetime.date.today())
            if st.form_submit_button("Aggiungi"):
                if p_ticker:
                    new_row = pd.DataFrame([{'Ticker': p_ticker, 'Acq_Price': p_price, 'Quantity': p_qty, 'Date': p_date, 'Type': 'Stock'}])
                    st.session_state.portfolio = pd.concat([st.session_state.portfolio, new_row], ignore_index=True)
                    st.rerun()

    if not st.session_state.portfolio.empty:
        pf_tickers = st.session_state.portfolio['Ticker'].unique().tolist()
        current_data = data_engine.get_data(pf_tickers, period="1d", interval="1d") if pf_tickers else {}
        
        st.session_state.portfolio['Current_Price'] = st.session_state.portfolio['Ticker'].apply(lambda t: current_data[t]['Close'].iloc[-1] if t in current_data and not current_data[t].empty else 0.0)
        st.session_state.portfolio['Market_Value'] = st.session_state.portfolio['Current_Price'] * st.session_state.portfolio['Quantity']
        st.session_state.portfolio['Gain_Loss'] = st.session_state.portfolio['Market_Value'] - (st.session_state.portfolio['Acq_Price'] * st.session_state.portfolio['Quantity'])
        
        st.dataframe(st.session_state.portfolio.style.format({'Acq_Price': '{:.2f}', 'Current_Price': '{:.2f}', 'Market_Value': '{:.2f}', 'Gain_Loss': '{:.2f}'}), use_container_width=True)
        
        total_value = st.session_state.portfolio['Market_Value'].sum()
        total_gain = st.session_state.portfolio['Gain_Loss'].sum()
        c1, c2 = st.columns(2)
        c1.metric("Totale Portfolio", f"€{total_value:,.2f}")
        c2.metric("Total Gain/Loss", f"€{total_gain:,.2f}", delta=f"{(total_gain/total_value)*100:.2f}%" if total_value>0 else "0%")
        st.plotly_chart(px.pie(st.session_state.portfolio, values='Market_Value', names='Ticker', title="Allocation"), width='stretch')


# --- PAGE: OPTIMIZATION ---
elif page == "Bilanciamento & Momentum":
    st.title("⚖️ Motore di Ottimizzazione")
    all_tickers = []
    for wl in st.session_state.watchlists.values():
        all_tickers.extend(wl)
    all_tickers.extend(st.session_state.portfolio['Ticker'].tolist())
    all_tickers = list(set(all_tickers))
    
    if all_tickers:
        with st.spinner("Calculating Momentum..."):
            hist_data = data_engine.get_data(all_tickers, period="3mo")
            mom_data = {t: finance_logic.calculate_momentum(df['Close']) for t, df in hist_data.items() if not df.empty}
            mom_df = pd.DataFrame(mom_data.items(), columns=['Ticker', 'Momentum']).sort_values('Momentum', ascending=False)
            st.plotly_chart(px.bar(mom_df, x='Ticker', y='Momentum', color='Momentum', color_continuous_scale='Bluered_r', title="Top Momentum (50D)"), width='stretch')
            
            st.subheader("Correlation Matrix")
            st.plotly_chart(px.imshow(finance_logic.calculate_correlation_matrix(hist_data), text_auto=True, title="Risk Correlation"), width='stretch')


# --- PAGE: GLOBAL MARKETS ---
elif page == "Indici & Mercati":
    st.title("🌍 Global Markets Overview")
    indices = {
        "US Tech (NASDAQ)": "^IXIC", "US Top 500 (S&P)": "^GSPC", "US Ind (Dow)": "^DJI", 
        "Small Cap": "^RUT", "Volatility (VIX)": "^VIX", "Germany (DAX)": "^GDAXI", 
        "Italy (MIB)": "FTSEMIB.MI", "Japan (Nikkei)": "^N225", "China (Shanghai)": "000001.SS", 
        "India (Nifty)": "^NSEI"
    }
    
    with st.spinner("Fetching global indices..."):
        data = data_engine.get_data(list(indices.values()), period="5d")
    
    cols = st.columns(3)
    for i, (name, ticker) in enumerate(indices.items()):
        with cols[i % 3]:
            if ticker in data and not data[ticker].empty:
                df = data[ticker]
                last = df['Close'].iloc[-1]
                prev = df['Close'].iloc[-2]
                delta = last - prev
                pct = (delta / prev) * 100
                st.metric(label=name, value=f"{last:,.2f}", delta=f"{pct:.2f}%")
                st.line_chart(df['Close'], height=100)
            else:
                st.warning(f"{name}: No Data")


# --- PAGE: FOREX ---
elif page == "Cambi & Asset Class":
    st.title("💱 Forex, Crypto & Commodities")
    assets = {
        "EUR/USD": "EURUSD=X", "USD/JPY": "USDJPY=X", 
        "Bitcoin": "BTC-USD", "Ethereum": "ETH-USD", 
        "Gold": "GC=F", "Oil (WTI)": "CL=F"
    }
    
    with st.spinner("Fetching asset data..."):
        data = data_engine.get_data(list(assets.values()), period="1mo", interval="1d")
        
    for name, ticker in assets.items():
        if ticker in data and not data[ticker].empty:
            df = data[ticker]
            last = df['Close'].iloc[-1]
            week_ago = df['Close'].iloc[-7] if len(df) >= 7 else df['Close'].iloc[0]
            
            day_chg = ((last - df['Close'].iloc[-2]) / df['Close'].iloc[-2]) * 100
            week_chg = ((last - week_ago) / week_ago) * 100
            
            with st.container():
                c1, c2, c3 = st.columns([1, 1, 2])
                c1.subheader(name)
                c2.metric("Price", f"{last:,.2f}", delta=f"{day_chg:.2f}% (1D)")
                c3.metric("Weekly Trend", f"{week_chg:.2f}% (1W)", delta_color="normal")
                st.divider()
