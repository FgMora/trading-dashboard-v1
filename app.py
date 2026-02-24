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
import valuation_engine

# Page Config
st.set_page_config(
    page_title="Trading Dashboard V8.2",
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
    /* Scanner Table Styles */
    .scanner-table {
        width: 100%;
        border-collapse: collapse;
        color: #e0e0e0;
        font-family: 'Source Sans Pro', sans-serif;
    }
    .scanner-table th {
        text-align: left;
        padding: 12px 15px;
        background-color: #262730;
        border-bottom: 2px solid #444;
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.85rem;
        letter-spacing: 0.5px;
    }
    .scanner-table tr {
        height: 60px; /* Target row height */
        border-bottom: 1px solid #333;
        transition: background-color 0.2s ease;
    }
    .scanner-table tr:hover {
        background-color: #2b2b3b;
    }
    .scanner-table td {
        padding: 10px 15px;
        vertical-align: middle;
    }
    /* Utility Classes */
    .positive { color: #4caf50; font-weight: bold; }
    .negative { color: #ff5252; font-weight: bold; }
    .neutral  { color: #9e9e9e; }
    .ticker-symbol { font-weight: 700; color: #64b5f6; }
    
    /* Attempt to increase generic DataFrame row height via CSS injection (limited support in Streamlit) */
    iframe[title="streamlit.dataframe_view.dataframe_view"] {
        height: 650px !important;
    }
    
    /* Footer Legend */
    .legend-footer {
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100%;
        background-color: #1a1a24;
        border-top: 1px solid #333;
        padding: 10px 20px;
        display: flex;
        justify-content: center;
        gap: 30px;
        z-index: 1000;
        font-size: 0.9rem;
        box-shadow: 0 -4px 10px rgba(0,0,0,0.3);
    }
    .legend-item { display: flex; align-items: center; gap: 8px; }
</style>
""", unsafe_allow_html=True)

# --- CONSTANTS & DEFAULTS ---
WATCHLIST_FILE = "watchlists.json"
LEVELS_FILE = "levels.json"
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

def load_levels():
    if os.path.exists(LEVELS_FILE):
        try:
            with open(LEVELS_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_levels(levels_data):
    with open(LEVELS_FILE, "w") as f:
        json.dump(levels_data, f)

# --- INITIALIZE SESSION STATE ---
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = pd.DataFrame(columns=['Ticker', 'Acq_Price', 'Quantity', 'Date', 'Type'])

if 'watchlists' not in st.session_state:
    st.session_state.watchlists = load_watchlists()

if 'custom_levels' not in st.session_state:
    st.session_state.custom_levels = load_levels()

if 'last_selected_ticker' not in st.session_state:
    st.session_state.last_selected_ticker = "" 

# Re-init Portfolio with correct columns if empty or structured wrong
if 'portfolio' not in st.session_state or st.session_state.portfolio.empty:
     st.session_state.portfolio = pd.DataFrame(columns=['Ticker', 'Acq_Price', 'Quantity', 'Date', 'Type'])

if 'watchlists' not in st.session_state:
    st.session_state.watchlists = load_watchlists()

# Initialize Settings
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
    "Portfolio", 
    "Indici & Macro"
])
st.sidebar.markdown("---")
st.sidebar.caption("Trading Dashboard V8.2")

# --- PAGE: DASHBOARD / WATCHLIST ANALYSIS ---
if page == "Dashboard / Watchlist":
    st.title("📊 Dashboard / Watchlist")
    
    # 1. Controls Section (Configurazione Grafico & Indicatori)
    # 1. Controls Section (Configurazione Grafico & Indicatori)
    with st.expander("⚙️ Advanced Analysis Tools & Indicators", expanded=False):
        # Create Tabs for cleaner UI
        tab_ind, tab_fib, tab_risk, tab_adv = st.tabs(["📉 Indicators", "🔢 Fibonacci", "⚖️ Risk Calc", "⚓ VWAP & Zones"])
        
        # --- TAB 1: INDICATORS ---
        with tab_ind:
            c_ind1, c_ind2 = st.columns(2)
            with c_ind1:
                st.subheader("Indicatori Attivi")
                st.session_state.active_indicators = st.multiselect(
                    "Select Indicators", 
                    ["RSI", "MACD", "Bollinger Bands", "EMA 50", "EMA 200", "Stochastic", "Parabolic SAR"],
                    default=st.session_state.active_indicators,
                    key="widget_active_indicators_dashboard"
                )
                st.caption("Exponential Moving Averages (EMA Settings)")
                c_ema1, c_ema2, c_ema3 = st.columns(3)
                st.session_state.ma_fast = c_ema1.slider("Fast", 1, 50, st.session_state.ma_fast)
                st.session_state.ma_medium = c_ema2.slider("Medium", 1, 100, st.session_state.ma_medium)
                st.session_state.ma_slow = c_ema3.slider("Slow", 50, 300, st.session_state.ma_slow)

            with c_ind2:
                st.subheader("Oscillatori Settings")
                c_osc1, c_osc2 = st.columns(2)
                st.session_state.rsi_period = c_osc1.number_input("RSI Period", value=st.session_state.rsi_period, min_value=1)
                st.session_state.bb_std = c_osc2.number_input("BB Std Dev", value=st.session_state.bb_std, min_value=0.1, step=0.1)
                
        # --- DATA MIGRATION LOGIC (Hidden) ---
        # Ensure selected ticker data structure is V10 compliant
        current_ticker = st.session_state.get("last_selected_ticker", "")
        if current_ticker and current_ticker in st.session_state.custom_levels:
            data = st.session_state.custom_levels[current_ticker]
            if isinstance(data, list): # Migrate old list format
                st.session_state.custom_levels[current_ticker] = {"levels": data, "fib": {}, "risk": {}, "vwap": {}, "zones": {}}
                save_levels(st.session_state.custom_levels)
        elif current_ticker and current_ticker not in st.session_state.custom_levels:
             st.session_state.custom_levels[current_ticker] = {"levels": [], "fib": {}, "risk": {}, "vwap": {}, "zones": {}}
        
        # Helper to get current ticker data safely
        def get_ticker_data():
            t = st.session_state.get("last_selected_ticker", "")
            if not t: return {"levels": [], "fib": {}, "risk": {}, "vwap": {}, "zones": {}}
            if t not in st.session_state.custom_levels:
                st.session_state.custom_levels[t] = {"levels": [], "fib": {}, "risk": {}, "vwap": {}, "zones": {}}
            return st.session_state.custom_levels[t]

        # --- TAB 2: FIBONACCI ---
        with tab_fib:
            st.subheader("📐 Fibonacci Retracement")
            c_fib1, c_fib2, c_fib3 = st.columns([1, 1, 1])
            t_data = get_ticker_data()
            fib_high = c_fib1.number_input("Swing High", value=t_data["fib"].get("high", 0.0))
            fib_low = c_fib2.number_input("Swing Low", value=t_data["fib"].get("low", 0.0))
            
            if c_fib3.button("Apply Fib"):
                if current_ticker:
                    st.session_state.custom_levels[current_ticker]["fib"] = {"high": fib_high, "low": fib_low}
                    save_levels(st.session_state.custom_levels)
                    st.rerun()

        # --- TAB 3: RISK CALCULATOR ---
        with tab_risk:
            st.subheader("⚖️ Risk Calculator")
            c_risk1, c_risk2, c_risk3, c_risk4 = st.columns(4)
            r_data = get_ticker_data()["risk"]
            
            entry = c_risk1.number_input("Entry Price", value=r_data.get("entry", 0.0))
            stop = c_risk2.number_input("Stop Loss", value=r_data.get("stop", 0.0))
            target = c_risk3.number_input("Take Profit", value=r_data.get("target", 0.0))
            capital = c_risk4.number_input("Capital (€)", value=20000)
            
            if entry > 0 and stop > 0 and target > 0:
                risk_per_share = abs(entry - stop)
                reward_per_share = abs(target - entry)
                rr_ratio = reward_per_share / risk_per_share if risk_per_share > 0 else 0
                
                max_loss_pct = 0.01 # 1% risk
                max_loss_amount = capital * max_loss_pct
                position_size = int(max_loss_amount / risk_per_share) if risk_per_share > 0 else 0
                position_value = position_size * entry
                
                st.caption(f"**R:R Ratio:** {rr_ratio:.2f} | **Size:** {position_size} shares ({position_value:.2f}€)")
            
            if st.button("Save Risk Params"):
                if current_ticker:
                    st.session_state.custom_levels[current_ticker]["risk"] = {"entry": entry, "stop": stop, "target": target}
                    save_levels(st.session_state.custom_levels)
                    st.rerun()

        # --- TAB 4: ADVANCED TOOLS ---
        with tab_adv:
            c_adv1, c_adv2 = st.columns(2)
            
            with c_adv1:
                st.subheader("⚓ Anchored VWAP")
                av_data = get_ticker_data()["vwap"]
                cal_date = str(datetime.date.today() - datetime.timedelta(days=30))
                anchor_date = st.date_input("Anchor Date", value=pd.to_datetime(av_data.get("date", cal_date)))
                if st.button("Set VWAP"):
                    if current_ticker:
                        st.session_state.custom_levels[current_ticker]["vwap"] = {"date": str(anchor_date)}
                        save_levels(st.session_state.custom_levels)
                        st.rerun()

            with c_adv2:
                st.subheader("🧱 Supply/Demand Zone")
                z_data = get_ticker_data()["zones"]
                z_start = st.number_input("Zone Top (Price)", value=z_data.get("top", 0.0))
                z_end = st.number_input("Zone Bottom (Price)", value=z_data.get("bottom", 0.0))
                if st.button("Set Zone"):
                    if current_ticker:
                        st.session_state.custom_levels[current_ticker]["zones"] = {"top": z_start, "bottom": z_end}
                        save_levels(st.session_state.custom_levels)
                        st.rerun()
            
            st.divider()
            # Custom Levels (Legacy/Simple)
            l_data = get_ticker_data()["levels"]
            levels_input = st.text_input("Simple Levels (CSV)", value=", ".join(map(str, l_data)))
            if st.button("Save Simple Levels"):
                 if current_ticker:
                    try:
                        new_levels = [float(x.strip()) for x in levels_input.split(",") if x.strip()]
                        st.session_state.custom_levels[current_ticker]["levels"] = new_levels
                        save_levels(st.session_state.custom_levels)
                        st.rerun()
                    except:
                        st.error("Invalid input")

    # 2. Controls: Selection & Timeframe
    with st.container():
        c1, c2, c3, c4, c5, c6 = st.columns([2, 2, 1, 1, 0.5, 0.5])
        
        categories = list(st.session_state.watchlists.keys())
        category = c1.selectbox("Category", categories)
        current_tickers = st.session_state.watchlists[category]
        selected_ticker = c2.selectbox("Ticker", current_tickers)
        
        # Store selected ticker for the expander above to use next run
        st.session_state["last_selected_ticker"] = selected_ticker
        
        timeframe = c3.selectbox("Timeframe", ["1D", "1W", "1M"], index=0)
        period = c4.selectbox("History", ["1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
        
        with c5.popover("➕ Add"):
             new_ticker = st.text_input("Ticker Symbol").upper()
             if st.button("Add"):
                if new_ticker and new_ticker not in st.session_state.watchlists[category]:
                    st.session_state.watchlists[category].append(new_ticker)
                    save_watchlists(st.session_state.watchlists)
                    st.success(f"Added {new_ticker}")
                    st.rerun()
        
        if c6.button("🗑️ Del"):
            if selected_ticker and selected_ticker in st.session_state.watchlists[category]:
                st.session_state.watchlists[category].remove(selected_ticker)
                save_watchlists(st.session_state.watchlists)
                st.success(f"Removed {selected_ticker}")
                st.rerun()

    # Map Timeframe
    if timeframe == "1D": interval, annual_factor = "1d", 252
    elif timeframe == "1W": interval, annual_factor = "1wk", 52
    elif timeframe == "1M": interval, annual_factor = "1mo", 12
    else: interval, annual_factor = "1d", 252
    
    st.subheader(f"{selected_ticker} Analysis 🚀")

    # Fetch Data
    with st.spinner('Loading data...'):
        data_dict = data_engine.get_data([selected_ticker], period=period, interval=interval)
        hist_fv = valuation_engine.calculate_historical_fair_value(selected_ticker)
        fv_data = None
        if not hist_fv.empty:
            last_fv_row = hist_fv.iloc[-1]
            fv_data = {
                "Graham Number": last_fv_row.get("Graham Number"),
                "Multiples (P/E)": last_fv_row.get("Multiples (P/E)"),
                "DCF": last_fv_row.get("DCF"),
                "Fair Value": last_fv_row.get("Historical_FV")
            }
        
        if selected_ticker in data_dict:
            df = data_dict[selected_ticker]
            info = data_engine.get_ticker_info(selected_ticker)
        else:
            st.error("Could not fetch price data.")
            st.stop()
            
    # --- FUNDAMENTALS & FAIR VALUE ---
    top_col1, top_col2 = st.columns(2)
    
    with top_col1:
        with st.container(border=True):
            st.markdown("#### 🏢 Dati Fondamentali")
            f_col1, f_col2 = st.columns(2)
            f_col3, f_col4 = st.columns(2)
            with f_col1: st.metric("P/E Ratio", f"{info.get('trailingPE', 'N/A')}")
            with f_col2: st.metric("Debt/Equity", f"{info.get('debtToEquity', 'N/A')}")
            with f_col3: 
                fcf = info.get('freeCashflow', 'N/A')
                st.metric("Free Cash Flow", f"{fcf:,}" if isinstance(fcf, (int, float)) else "N/A")
            with f_col4: 
                rev_growth = info.get('revenueGrowth', 'N/A')
                st.metric("Revenue Growth (YoY)", f"{rev_growth*100:.2f}%" if isinstance(rev_growth, float) else "N/A")

            # --- STATS ---
            st.divider()
            volatility = finance_logic.calculate_volatility(df['Close'], window=annual_factor)
            sharpe = finance_logic.calculate_sharpe_ratio(df['Close'], window=annual_factor)
            s_col1, s_col2, s_col3 = st.columns(3)
            vol_label = f"Volatility ({timeframe} Annualized)" if timeframe != "1D" else "Annualized Volatility"
            with s_col1: st.metric(vol_label, f"{volatility*100:.2f}%")
            with s_col2: st.metric("Sharpe Ratio", f"{sharpe:.2f}")
            with s_col3: st.metric("Beta (vs SP500)", f"{info.get('beta', 'N/A')}")
            
    with top_col2:
        with st.container(border=True):
            st.markdown("#### ⚖️ Analisi Fair Value")
            if fv_data:
                # Prepare data for the DataFrame
                fv_rows = []
                for model_name in ["Graham Number", "Multiples (P/E)", "DCF"]:
                    val = fv_data.get(model_name)
                    val_str = f"{val:.2f}" if val is not None else "N/A"
                    fv_rows.append({"Modello": model_name, "Valore Stimato": val_str})
                
                # Add the Mean (Fair Value) as the last row
                mean_val = fv_data.get("Fair Value")
                mean_str = f"{mean_val:.2f}" if mean_val is not None else "N/A"
                fv_rows.append({"Modello": "Fair Value Medio", "Valore Stimato": mean_str})
                
                fv_df = pd.DataFrame(fv_rows)
                
                # Display as a dataframe
                st.dataframe(
                    fv_df, 
                    hide_index=True, 
                    use_container_width=True,
                    column_config={
                        "Modello": st.column_config.TextColumn("Modello", width="medium"),
                        "Valore Stimato": st.column_config.TextColumn("Valore Stimato", width="small"),
                    }
                )
            else:
                st.warning("Dati Fair Value non disponibili per questo ticker.")

    # --- CHART WITH INDICATORS ---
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

    df[f'EMA_{ma_medium}'] = finance_logic.calculate_ema(df['Close'], ma_medium)
    df[f'EMA_{ma_slow}'] = finance_logic.calculate_ema(df['Close'], ma_slow)
    if f'EMA_{ma_fast}' not in df.columns: 
         df[f'EMA_{ma_fast}'] = finance_logic.calculate_ema(df['Close'], ma_fast)
    
    if "RSI" in active_indicators: df['RSI'] = finance_logic.calculate_rsi(df['Close'], period=rsi_period)
    if "MACD" in active_indicators:
        macd_data = finance_logic.calculate_macd(df['Close'], fast=macd_fast, slow=macd_slow, signal=macd_signal)
        df = df.join(macd_data)
    if "Bollinger Bands" in active_indicators:
        df['BB_Upper'], df['BB_Lower'] = finance_logic.calculate_bollinger_bands(df['Close'], window=bb_period, num_std=bb_std)
    if "EMA 50" in active_indicators: df['EMA_50'] = finance_logic.calculate_ema(df['Close'], ma_medium)
    if "EMA 200" in active_indicators: df['EMA_200'] = finance_logic.calculate_ema(df['Close'], ma_slow)
    if "Stochastic" in active_indicators: df['Stoch_K'], df['Stoch_D'] = finance_logic.calculate_stochastic(df)
    if "Parabolic SAR" in active_indicators: df['SAR'] = finance_logic.calculate_parabolic_sar(df)
        
    rows = 1
    row_heights = [0.6]
    subplot_titles = ["Price Action"]
    if "RSI" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("RSI")
    if "MACD" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("MACD")
    if "Stochastic" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("Stochastic")
        
    total_h = sum(row_heights)
    row_heights = [h/total_h for h in row_heights]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=row_heights, subplot_titles=subplot_titles)
    
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name=selected_ticker), row=1, col=1)
    
    # --- HISTORICAL FAIR VALUE BAND (Step-Line) ---
    if not hist_fv.empty:
        hist_fv_clean = hist_fv.dropna(subset=['Historical_FV'])
        if not hist_fv_clean.empty:
            fv_dates = hist_fv_clean['Date']
            fv_vals = hist_fv_clean['Historical_FV']
            fv_upper = fv_vals * 1.10
            fv_lower = fv_vals * 0.90
            
            # Extend step line up to today's price data end
            if not df.empty and df.index[-1] > fv_dates.iloc[-1]:
                last_dt = df.index[-1]
                fv_dates = pd.concat([fv_dates, pd.Series([last_dt])], ignore_index=True)
                fv_vals = pd.concat([fv_vals, pd.Series([fv_vals.iloc[-1]])], ignore_index=True)
                fv_upper = pd.concat([fv_upper, pd.Series([fv_upper.iloc[-1]])], ignore_index=True)
                fv_lower = pd.concat([fv_lower, pd.Series([fv_lower.iloc[-1]])], ignore_index=True)

            # Draw Upper Invisible Line
            fig.add_trace(go.Scatter(x=fv_dates, y=fv_upper, mode='lines', line_shape='hv', line=dict(color='rgba(0,0,0,0)'), showlegend=False, hoverinfo='skip'), row=1, col=1)
            # Draw Lower Line with Fill towards Upper
            fig.add_trace(go.Scatter(x=fv_dates, y=fv_lower, mode='lines', line_shape='hv', fill='tonexty', fillcolor='rgba(255, 165, 0, 0.15)', line=dict(color='rgba(0,0,0,0)'), name='Margin of Safety', hoverinfo='skip'), row=1, col=1)
            # Draw Central Step-Line
            fig.add_trace(go.Scatter(x=fv_dates, y=fv_vals, mode='lines', line_shape='hv', line=dict(color='gold', width=2, dash='dash'), name='Fair Value (Est.)'), row=1, col=1)

    # --- V10.0 CHART LAYERS ---
    # Custom Levels (Support/Resistance)
    if selected_ticker in st.session_state.custom_levels:
        c_levels = st.session_state.custom_levels[selected_ticker]
        
        # 1. Simple Levels (Legacy list or dict key)
        if isinstance(c_levels, list):
            for lvl in c_levels:
                fig.add_hline(y=lvl, line_dash="dash", line_color="yellow", line_width=1, row=1, col=1)
        elif isinstance(c_levels, dict):
             for lvl in c_levels.get("levels", []):
                fig.add_hline(y=lvl, line_dash="dash", line_color="yellow", line_width=1, row=1, col=1, annotation_text=str(lvl))
             
             # 2. Fibonacci Retracement
             fib = c_levels.get("fib", {})
             if fib.get("high") and fib.get("low"):
                 high, low = fib["high"], fib["low"]
                 diff = high - low
                 levels = {0: "0%", 0.236: "23.6%", 0.382: "38.2%", 0.5: "50%", 0.618: "61.8%", 0.786: "78.6%", 1: "100%"}
                 for ratio, label in levels.items():
                     price = high - (diff * ratio) if high > low else low + (abs(diff) * ratio)
                     fig.add_hline(y=price, line_dash="dot", line_color="rgba(0, 255, 255, 0.5)", row=1, col=1, 
                                   annotation_text=f"Fib {label} ({price:.2f})", annotation_position="right")

             # 3. Risk Calculator (Visual Zones)
             risk = c_levels.get("risk", {})
             if risk.get("entry") and risk.get("stop") and risk.get("target"):
                 # Stop Loss Zone (Red)
                 fig.add_shape(type="rect", x0=df.index[0], x1=df.index[-1], y0=risk["stop"], y1=risk["entry"],
                               fillcolor="rgba(255, 0, 0, 0.1)", line_width=0, row=1, col=1)
                 # Take Profit Zone (Green)
                 fig.add_shape(type="rect", x0=df.index[0], x1=df.index[-1], y0=risk["entry"], y1=risk["target"],
                               fillcolor="rgba(0, 255, 0, 0.1)", line_width=0, row=1, col=1)

             # 4. Supply/Demand Zones
             zones = c_levels.get("zones", {})
             if zones.get("top") and zones.get("bottom"):
                 fig.add_shape(type="rect", x0=df.index[0], x1=df.index[-1], y0=zones["bottom"], y1=zones["top"],
                               fillcolor="rgba(255, 165, 0, 0.15)", line_width=0, row=1, col=1) # Orange tint
             
             # 5. Anchored VWAP
             vwap_sets = c_levels.get("vwap", {})
             if vwap_sets.get("date"):
                 try:
                     vwap_series = finance_logic.calculate_anchored_vwap(df, vwap_sets["date"])
                     if not vwap_series.empty:
                         fig.add_trace(go.Scatter(x=df.index, y=vwap_series, mode='lines', 
                                                  line=dict(color='gold', width=2), name=f'AVWAP ({vwap_sets["date"]})'), row=1, col=1)
                 except Exception as e:
                     st.error(f"VWAP Error: {e}")

    # Always-on SMAs
    fig.add_trace(go.Scatter(x=df.index, y=df[f'EMA_{ma_medium}'], line=dict(color='orange', width=2), name=f'EMA {ma_medium}'), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df[f'EMA_{ma_slow}'], line=dict(color='blue', width=2), name=f'EMA {ma_slow}'), row=1, col=1)
    
    if "Bollinger Bands" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], line=dict(color='gray', width=1.5, dash='dash'), name=f'BB Upper ({bb_period}, {bb_std})'), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['BB_Lower'], line=dict(color='gray', width=1.5, dash='dash'), name='BB Lower', fill='tonexty'), row=1, col=1)
    if "EMA 50" in active_indicators: fig.add_trace(go.Scatter(x=df.index, y=df['EMA_50'], line=dict(color='orange', width=2, dash='dot'), name=f'EMA {ma_medium} (Sel)'), row=1, col=1)
    if "EMA 200" in active_indicators: fig.add_trace(go.Scatter(x=df.index, y=df['EMA_200'], line=dict(color='blue', width=2, dash='dot'), name=f'EMA {ma_slow} (Sel)'), row=1, col=1)
    if "Parabolic SAR" in active_indicators: fig.add_trace(go.Scatter(x=df.index, y=df['SAR'], mode='markers', marker=dict(color='white', size=4), name='SAR'), row=1, col=1)
        
    current_row = 2
    if "RSI" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name=f'RSI ({rsi_period})', line=dict(color='purple', width=2)), row=current_row, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", line_width=1.5, row=current_row, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", line_width=1.5, row=current_row, col=1)
        current_row += 1
    if "MACD" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], name=f'MACD ({macd_fast},{macd_slow})', line=dict(color='blue', width=2)), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['MACD_Signal'], name=f'Signal ({macd_signal})', line=dict(color='orange', width=2)), row=current_row, col=1)
        fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], name='Hist'), row=current_row, col=1)
        current_row += 1
    if "Stochastic" in active_indicators:
        fig.add_trace(go.Scatter(x=df.index, y=df['Stoch_K'], name='Stoch %K', line=dict(color='cyan', width=2)), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df['Stoch_D'], name='Stoch %D', line=dict(color='magenta', width=2)), row=current_row, col=1)
        fig.add_hline(y=80, line_dash="dash", line_color="red", line_width=1.5, row=current_row, col=1)
        fig.add_hline(y=20, line_dash="dash", line_color="green", line_width=1.5, row=current_row, col=1)
        current_row += 1
        
    fig.update_layout(
        height=900, 
        template="plotly_dark", 
        showlegend=False,
        font=dict(family="Arial, Helvetica, sans-serif", size=13),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        hovermode="x unified",
        modebar=dict(orientation='v') # Vertical toolbar
    )
    fig.update_xaxes(rangeslider_visible=False)
    
    st.plotly_chart(
        fig, 
        use_container_width=True,
        config={
            'displayModeBar': True,
            'displaylogo': False,
            'responsive': True,
            'modeBarButtonsToAdd': ['drawline', 'drawrect', 'eraselayer'],
            'toImageButtonOptions': {
                'format': 'svg',
                'filename': f'{selected_ticker}_chart_vector',
                'height': 900,
                'width': 1600,
                'scale': 1 
            },
            'modeBarButtonsToRemove': ['lasso2d', 'select2d']
        }
    )
    
    st.divider()
    st.caption("🔍 **Legenda Tecnica Chart**")
    st.markdown("Use the 'Configurazione' expander above to adjust parameters.")


# --- PAGE: MARKET SCANNER ---
elif page == "Market Scanner":
    st.title("🛰️ Market Scanner & Trend")
    
    # 1. Controls (Filters)
    with st.expander("⚙️ Filtri Scanner & Timeframe", expanded=False):
        c_scan1, c_scan2 = st.columns(2)
        scan_period = c_scan1.selectbox("Orizzonte Temporale Scanner", ["1mo", "3mo", "6mo", "1y"], index=1)
        st.caption(f"Scans all tickers in Watchlist & Portfolio.")
    
    update_time = datetime.datetime.now().strftime("%H:%M:%S")
    st.markdown(f"**🕒 Last Updated:** `{update_time}`")
    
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
                rsi = finance_logic.calculate_rsi(df['Close'], period=st.session_state.rsi_period)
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
                
                # Scanner Row Calculation (Fair Value)
                hist_fv = valuation_engine.calculate_historical_fair_value(ticker)
                fv = None
                if not hist_fv.empty:
                    last_fv_row = hist_fv.iloc[-1]
                    fv = last_fv_row.get("Historical_FV")
                    
                if fv and not pd.isna(fv) and fv > 0:
                    discount_pct = ((df['Close'].iloc[-1] - fv) / fv) * 100
                    fv_str = f"{fv:.2f}"
                    discount_str = f"{discount_pct:+.2f}%"
                else:
                    fv_str = "N/A"
                    discount_str = "N/A"
                
                scanner_rows.append({
                    "Ticker": ticker,
                    "Price": df['Close'].iloc[-1],
                    "Fair Value (Est.)": fv_str,
                    "Discount/Premium %": discount_str,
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
                        "Fair Value (Est.)": st.column_config.TextColumn("Fair Value"),
                        "Discount/Premium %": st.column_config.TextColumn("Prem/Disc %"),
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

    # Static Legend Footer
    st.markdown("""
        <div class="legend-footer">
            <div class="legend-item"><span style="font-size:1.2rem;">🟢/🔴</span> MACD Direction</div>
            <div class="legend-item"><span style="font-size:1.2rem;">📊</span> Momentum Strength</div>
            <div class="legend-item"><span style="font-size:1.2rem;">⭐</span> Golden Cross</div>
            <div class="legend-item"><span style="font-size:1.2rem;">🔄</span> Running (Active)</div>
        </div>
    """, unsafe_allow_html=True)


# --- PAGE: PORTFOLIO ---
elif page == "Portfolio":
    st.title("💼 Portfolio")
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


# --- PAGE: INDICI & MACRO ---
elif page == "Indici & Macro":
    st.title("🌍 Indici & Macro")
    tab1, tab2 = st.tabs(["Global Indices", "Forex & Commodities"])
    
    with tab1:
        st.subheader("Major Indices")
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

    with tab2:
        st.subheader("Forex, Crypto & Commodities")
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
