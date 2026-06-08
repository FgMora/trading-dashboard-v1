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
import strategy_engine as se
import threading
from streamlit_autorefresh import st_autorefresh

# --- SETTINGS PERSISTENCE ---
SETTINGS_FILE = "settings.json"
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"auto_refresh_minutes": 15}

def save_settings(settings_data):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings_data, f)

# Load global settings
global_settings = load_settings()
refresh_minutes = global_settings.get("auto_refresh_minutes", 15)

# Page Config
st.set_page_config(
    page_title="Trading Dashboard V8.2",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Start Auto Refresh based on user setting
st_autorefresh(interval=refresh_minutes * 60 * 1000, key="global_refresh")

# --- BACKGROUND SYNC DAEMON ---
@st.cache_resource
def start_background_sync():
    """Starts the background sync worker once per server lifecycle."""
    sync_thread = threading.Thread(target=data_engine.background_sync_worker, daemon=True)
    sync_thread.start()
    return sync_thread

# Initialize Daemon
start_background_sync()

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
PORTFOLIOS_FILE = "portfolios.json"
DEFAULT_WATCHLISTS = {
    "Tech NASDAQ": ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"],
    "Lusso EU": ["MC.PA", "KER.PA", "RMS.PA", "RACE.MI"],
    "Banking US": ["JPM", "BAC", "WFC", "C"],
    "Banking EU": ["ISP.MI", "UCG.MI", "BNP.PA", "DBK.DE"],
    "Agricoltura": ["DE", "CNH", "ADM", "BG"]
}
DEFAULT_PORTFOLIOS = {
  "Real_Portfolios": {
    "Main_Account": {
      "Descrizione": "Portafoglio reale per tracking manuale",
      "Open_Positions": {},
      "Closed_Trades": []
    }
  },
  "Virtual_Portfolios": {
    "Algo_Strategia_Test_01": {
      "Settings": {
        "Initial_Capital": 10000.0,
        "Current_Cash": 10000.0,
        "Currency": "USD",
        "Max_Risk_Per_Trade_Pct": 1.0
      },
      "Open_Positions": {},
      "Closed_Trades": []
    }
  }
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

def load_portfolios():
    if os.path.exists(PORTFOLIOS_FILE):
        try:
            with open(PORTFOLIOS_FILE, "r") as f:
                data = json.load(f)
                if "Real" in data or "Virtual" in data:
                    return DEFAULT_PORTFOLIOS
                return data
        except:
            return DEFAULT_PORTFOLIOS
    return DEFAULT_PORTFOLIOS

def save_portfolios(data):
    with open(PORTFOLIOS_FILE, "w") as f:
        json.dump(data, f, indent=4)

def format_market_cap(value):
    if not value or pd.isna(value): return "N/A"
    try:
        value = float(value)
    except:
        return "N/A"
    if value >= 1e12: return f"{value/1e12:.2f}T"
    if value >= 1e9: return f"{value/1e9:.2f}B"
    if value >= 1e6: return f"{value/1e6:.2f}M"
    return f"{value:,.0f}"

import yfinance as yf
@st.cache_data(ttl=86400)
def get_financials_cached(ticker_str):
    try:
        t = yf.Ticker(ticker_str)
        return t.financials, t.quarterly_financials
    except Exception:
        return pd.DataFrame(), pd.DataFrame()

# --- INITIALIZE SESSION STATE ---
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = None

if 'portfolios' not in st.session_state:
    st.session_state.portfolios = load_portfolios()

if 'watchlists' not in st.session_state:
    st.session_state.watchlists = load_watchlists()

if 'custom_levels' not in st.session_state:
    st.session_state.custom_levels = load_levels()

if 'last_selected_ticker' not in st.session_state:
    st.session_state.last_selected_ticker = "" 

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
    "Indici & Macro",
    "Ricerca Titoli",
    "Watchlist", 
    "Market Scanner",
    "Portfolio",
    "⚙️ Impostazioni Globali"
])
st.sidebar.markdown("---")
st.sidebar.caption("Trading Dashboard V8.2")

# --- PAGE: RICERCA TITOLI (Ex Dashboard) ---
if page == "Ricerca Titoli":
    st.title("🔍 Ricerca Titoli")
    
    # Simple Search Navigation
    col_search, col_time = st.columns([3, 1])
    search_ticker = col_search.text_input("🔍 Cerca un Ticker (es. AAPL, NVDA, RACE.MI)...", value="AAPL").upper()
    time_preset = col_time.selectbox("Timeframe", ["1mo", "3mo", "1y", "5y"], index=2)
    
    # --- AGGIUNGI A WATCHLIST ---
    with st.expander("➕ Aggiungi a Watchlist", expanded=False):
        wl_keys = list(st.session_state.watchlists.keys())
        if wl_keys:
            c_wl1, c_wl2 = st.columns([3, 1])
            target_wl = c_wl1.selectbox("Seleziona la Watchlist di destinazione", wl_keys)
            if c_wl2.button("Aggiungi Ticker", width="stretch"):
                if search_ticker:
                    current_list = st.session_state.watchlists[target_wl]
                    if search_ticker not in current_list:
                        current_list.append(search_ticker)
                        st.session_state.watchlists[target_wl] = current_list
                        # Save directly
                        save_watchlists(st.session_state.watchlists)
                        st.success(f"✅ {search_ticker} aggiunto a {target_wl}!")
                    else:
                        st.warning("⚠️ Il Ticker è già presente in questa lista.")
        else:
            st.info("Nessuna Watchlist disponibile. Creane una dal file watchlists.json.")

    st.subheader(f"{search_ticker} Overview")
    
    is_fresh = data_engine.is_prices_cache_fresh(search_ticker)
    if is_fresh:
        data_res = data_engine.get_data([search_ticker], period=time_preset, interval="1d")
    else:
        with st.spinner("Caricamento dati..."):
            data_res = data_engine.get_data([search_ticker], period=time_preset, interval="1d")
        
    if search_ticker in data_res and not data_res[search_ticker].empty:
        df = data_res[search_ticker]
        
        # Create minimal high quality chart with subplots (Price + Volume)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                            vertical_spacing=0.03, subplot_titles=(None, None), 
                            row_width=[0.2, 0.7])
        
        # Row 1: Candlestick (Clean)
        fig.add_trace(go.Candlestick(x=df.index,
                        open=df['Open'],
                        high=df['High'],
                        low=df['Low'],
                        close=df['Close'],
                        name=search_ticker), 
                        row=1, col=1)
        
        # Row 2: Volume
        colors = ['red' if row['Open'] - row['Close'] >= 0 else 'green' for index, row in df.iterrows()]
        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=colors, name='Volume'), row=2, col=1)
        
        fig.update_layout(
            height=700,
            template="plotly_dark",
            showlegend=False,
            margin=dict(l=0, r=0, t=30, b=0),
            xaxis_rangeslider_visible=False,
            xaxis2_rangeslider_visible=False
        )
        
        st.plotly_chart(
            fig,
            width="stretch",
            config={
                'displayModeBar': True,
                'displaylogo': False,
                'toImageButtonOptions': {'format': 'svg', 'filename': f'{search_ticker}_clean', 'scale': 1}
            }
        )
        
        # Simple minimal info below chart
        info = data_engine.get_ticker_info(search_ticker)
        st.markdown("---")
        cc1, cc2, cc3 = st.columns(3)
        with cc1:
            st.metric("Ultimo Prezzo", f"{df['Close'].iloc[-1]:.2f}", 
                      delta=f"{(df['Close'].iloc[-1] - df['Close'].iloc[-2])/df['Close'].iloc[-2]*100:.2f}%")
        with cc2:
            st.metric("Volume Odierno", f"{df['Volume'].iloc[-1]:,}")
        with cc3:
            name = info.get("shortName", search_ticker)
            st.metric("Azienda", name)
            
    else:
        st.warning(f"Impossibile trovare dati per {search_ticker}")

# --- PAGE: WATCHLIST ANALYSIS ---
elif page == "Watchlist":
    st.title("📋 Watchlist Pro")
    
    # 1. Controls Section (Configurazione Grafico & Indicatori)
    # 1. Controls Section (Configurazione Grafico & Indicatori)
    with st.expander("⚙️ Advanced Analysis Tools & Indicators", expanded=False):
        # Create Tabs for cleaner UI
        tab_ind, tab_fib, tab_risk, tab_adv, tab_backtest = st.tabs(["📉 Indicators", "🔢 Fibonacci", "⚖️ Risk Calc", "⚓ VWAP & Zones", "📈 Backtest Strategia"])
        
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
                
                st.divider()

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
            
            # Toggles
            c_t1, c_t2 = st.columns(2)
            with c_t1: show_manual_fibo = st.toggle("📐 Mostra Fibonacci Manuale", value=False)
            with c_t2: auto_fibo = st.toggle("🪄 Mostra Auto-Fibonacci", value=False)
            
            st.caption("Imposta Livelli Manuali")
            c_fib1, c_fib2, c_fib3 = st.columns([1, 1, 1])
            t_data = get_ticker_data()
            fib_high = c_fib1.number_input("Swing High", value=t_data["fib"].get("high", 0.0))
            fib_low = c_fib2.number_input("Swing Low", value=t_data["fib"].get("low", 0.0))
            
            if c_fib3.button("Salva Manual Fib"):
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

        # --- TAB 5: BACKTEST STRATEGIA ---
        with tab_backtest:
            st.subheader("📈 Motore di Backtesting (Vettoriale)")
            c_bt1, c_bt2, c_bt3, c_bt4 = st.columns([2, 1, 1, 1])
            selected_strategy = c_bt1.selectbox("Strategia", ["Test 01 - Tripla Confluenza"])
            capital_input = c_bt2.number_input("Capitale Iniziale (€)", value=1000.0, min_value=100.0, step=100.0)
            tf_eval = c_bt3.selectbox("Periodo Valut.", ["1y", "2y", "5y", "max"], index=0)
            
            if c_bt4.button("Avvia Simulazione", width="stretch"):
                if current_ticker:
                    with st.spinner("Scarico dati storici massicci e calcolo Indicatori in corso..."):
                        # 1. Fetch Dati Massivi per riscaldamento indicatori
                        d_dict = data_engine.get_data([current_ticker], period="max", interval="1d")
                        if current_ticker in d_dict and not d_dict[current_ticker].empty:
                            df_bt = d_dict[current_ticker].copy()
                            
                            # 2. Calcoli globali (Warm Up Perfetto)
                            df_bt = finance_logic.scan_patterns(df_bt)
                            
                            h_fv = valuation_engine.calculate_historical_fair_value(current_ticker)
                            fv_bt = h_fv.iloc[-1].get("Historical_FV") if not h_fv.empty else None
                            
                            strategy = se.Test01Strategy()
                            df_prep = strategy.prepare_data(df_bt)
                            
                            # 3. Troncamento al Periodo Selezionato dall'utente
                            if df_prep.empty:
                                st.warning("Errore nella preparazione matematica.")
                                st.stop()
                                
                            last_date = df_prep.index.max()
                            if tf_eval == "1y":
                                cutoff_date = last_date - pd.Timedelta(days=365)
                            elif tf_eval == "2y":
                                cutoff_date = last_date - pd.Timedelta(days=730)
                            elif tf_eval == "5y":
                                cutoff_date = last_date - pd.Timedelta(days=1825)
                            else:
                                cutoff_date = df_prep.index.min()
                            
                            df_eval = df_prep[df_prep.index >= cutoff_date].copy()
                            if df_eval.empty:
                                st.error("Dati temporali insufficienti dopo il taglio locale.")
                                st.stop()
                                
                            # 4. Calcolo Dinamico Fibonacci SOLO sulla finestra in analisi
                            max_p = df_eval['High'].max()
                            min_p = df_eval['Low'].min()
                            diff_p = max_p - min_p
                            f0 = max_p
                            f50 = max_p - 0.5 * diff_p
                            f618 = max_p - 0.618 * diff_p
                            f786 = max_p - 0.786 * diff_p
                            
                            # 5. Generazione Segnali e Motore di Test sul blocco troncato
                            df_sig = strategy.generate_signals(df_eval, fair_value=fv_bt, fibo_0=f0, fibo_50=f50, fibo_618=f618, fibo_786=f786)
                            res = se.run_backtest(df_sig, fibo_0=f0, fibo_786=f786, capitale_iniziale=capital_input)
                            
                            st.session_state[f"bt_results_{current_ticker}"] = res
                            st.session_state[f"bt_signals_{current_ticker}"] = df_sig
                            st.session_state[f"bt_fibo_{current_ticker}"] = {
                                "tp": f0, 
                                "sl": f786, 
                                "f50": f50, 
                                "f618": f618, 
                                "fv": fv_bt
                            }
                        else:
                            st.error("Dati insufficienti per il backtest massivo.")
            
            # Rendering dei risultati
            bt_key = f"bt_results_{current_ticker}"
            if bt_key in st.session_state and st.session_state[bt_key]:
                res = st.session_state[bt_key]
                st.divider()
                kb1, kb2, kb3 = st.columns(3)
                kb1.metric("Capitale Finale", f"€{res['capitale_finale']:.2f}")
                kb2.metric("Rendimento Netto", f"{res['rendimento_pct']:.2f}%")
                kb3.metric("Win Rate", f"{res['win_rate']:.1f}%")
                
                st.caption("📈 Equity Curve (Valore del portafoglio nel tempo)")
                st.line_chart(res['equity_curve'])
                
                with st.expander("📝 Log Operazioni Avanzato", expanded=False):
                    if res['log_operazioni']:
                        st.dataframe(pd.DataFrame(res['log_operazioni']), use_container_width=True, hide_index=True)
                    else:
                        st.info("Nessuna operazione di trading eseguita secondo la strategia in questo lasso di tempo.")

                # --- LIVE SIGNAL DETECTION & PAPER TRADING EXECUTION ---
                df_sig_eval = st.session_state.get(f"bt_signals_{current_ticker}")
                fibo_data = st.session_state.get(f"bt_fibo_{current_ticker}", {"tp": 0.0, "sl": 0.0})
                
                if "f50" in fibo_data:
                    fv_val = fibo_data.get('fv')
                    fv_str = f"€{fv_val:.2f}" if fv_val is not None and not np.isnan(fv_val) else "N/A"
                    st.info(f"🎯 **Target Ingressi Strategia**\n\nPer triggerare un setup valido, il prezzo deve rientrare nei seguenti parametri e chiudere con un pattern rialzista:\n- **Sotto il Fair Value:** {fv_str}\n- **Sotto il Fibo 50%:** €{fibo_data.get('f50', 0.0):.2f}\n- **Sopra il Fibo 61.8%:** €{fibo_data.get('f618', 0.0):.2f}")

                if df_sig_eval is not None and not df_sig_eval.empty:
                    last_row = df_sig_eval.iloc[-1]
                    last_date = df_sig_eval.index[-1].strftime('%Y-%m-%d')
                    
                    if last_row.get('Buy_Signal', False) == True:
                        st.success(f"🚨 SEGNALE ATTIVO OGGI ({last_date})! Condizione della strategia Test01 confermata. 🚨")
                        
                        tp_val = fibo_data["tp"]
                        sl_val = fibo_data["sl"]
                        entry_price = last_row.get('Close', 0.0)
                        
                        st.markdown(f"**Setup Operativo Suggerito**: Entry @ ~{entry_price:.2f} | Stop Loss (78.6%) @ {sl_val:.2f} | Take Profit (0%) @ {tp_val:.2f}")
                        
                        with st.form(key=f"paper_trade_form_{current_ticker}"):
                            st.write("### 💻 Esegui in Paper Trading (Live Algo)")
                            inv_amount = st.number_input("Capitale da investire (€)", value=1000.0, min_value=1.0, step=100.0)
                            
                            submit_trade = st.form_submit_button("Esegui Ordine Virtuale", type="primary", use_container_width=True)
                            
                            if submit_trade:
                                ports = load_portfolios()
                                algo_portfolio = ports.get("Virtual_Portfolios", {}).get("Algo_Strategia_Test_01")
                                
                                if algo_portfolio:
                                    current_cash = algo_portfolio["Settings"]["Current_Cash"]
                                    
                                    if current_cash >= inv_amount:
                                        # Deduce funds
                                        algo_portfolio["Settings"]["Current_Cash"] -= inv_amount
                                        
                                        # Calculate shares
                                        shares_to_buy = inv_amount / entry_price if entry_price > 0 else 0
                                        
                                        # Add to open positions
                                        trade_id = f"TRADE_{current_ticker}_{last_date}"
                                        algo_portfolio["Open_Positions"][trade_id] = {
                                            "Ticker": current_ticker,
                                            "Entry_Date": last_date,
                                            "Entry_Price": entry_price,
                                            "Shares": shares_to_buy,
                                            "Invested_Amount": inv_amount,
                                            "Stop_Loss": sl_val,
                                            "Take_Profit": tp_val
                                        }
                                        save_portfolios(ports)
                                        st.success(f"Ordine eseguito! {shares_to_buy:.2f} quote di {current_ticker} acquistate. Cassa residua: €{algo_portfolio['Settings']['Current_Cash']:.2f}")
                                        st.balloons()
                                    else:
                                        st.error(f"Fondi Insufficienti. Cassa disponibile: €{current_cash:.2f}")
                                else:
                                    st.error("Errore: Il portafoglio virtuale 'Algo_Strategia_Test_01' non è stato trovato in portfolios.json!")

    # 2. Controls: Algorithmic Pattern Scanner
    with st.expander("🔎 Scanner Pattern Candlestick", expanded=False):
        c_p1, c_p2, c_p3, c_p4 = st.columns(4)
        show_bull_eng = c_p1.toggle("🟢 Bullish Engulfing", value=False)
        show_bear_eng = c_p2.toggle("🔴 Bearish Engulfing", value=False)
        show_hammer = c_p3.toggle("🔨 Hammer (Rejection)", value=False)
        show_star = c_p4.toggle("🌠 Shooting Star (Rejection)", value=False)
        
        st.divider()
        c_p5, c_p6, c_p7 = st.columns(3)
        show_morning_star = c_p5.toggle("🌅 Morning Star", value=False)
        show_evening_star = c_p6.toggle("🌑 Evening Star", value=False)
        show_inside_bar = c_p7.toggle("🗜️ Inside Bar (Harami)", value=False)
        
        c_p8, c_p9 = st.columns(2)
        show_piercing = c_p8.toggle("↗️ Piercing Line", value=False)
        show_dark_cloud = c_p9.toggle("🌩️ Dark Cloud Cover", value=False)

    # 3. Controls: Selection & Timeframe
    with st.expander("📁 Crea Nuova Watchlist", expanded=False):
        c_wl1, c_wl2 = st.columns([3, 1])
        new_wl_name = c_wl1.text_input("Nome nuova categoria", key="new_wl_name_input")
        if c_wl2.button("Aggiungi Categoria"):
            if new_wl_name:
                try:
                    with open(WATCHLIST_FILE, "r") as f:
                        data = json.load(f)
                except:
                    data = {}
                if new_wl_name not in data:
                    data[new_wl_name] = []
                    save_watchlists(data)
                    st.session_state.watchlists = data
                    st.success(f"Categoria '{new_wl_name}' creata!")
                    st.rerun()
                else:
                    st.warning("Categoria già esistente.")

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
    is_fresh = interval == "1d" and data_engine.is_prices_cache_fresh(selected_ticker)
    
    def load_dashboard_data():
        d_dict = data_engine.get_data([selected_ticker], period=period, interval=interval)
        h_fv = valuation_engine.calculate_historical_fair_value(selected_ticker)
        i = {}
        if selected_ticker in d_dict:
            i = data_engine.get_ticker_info(selected_ticker)
        return d_dict, h_fv, i

    if is_fresh:
        data_dict, hist_fv, info = load_dashboard_data()
    else:
        with st.spinner('Loading data...'):
            data_dict, hist_fv, info = load_dashboard_data()
            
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
    else:
        st.error("Could not fetch price data.")
        st.stop()
            
    # --- FUNDAMENTALS & FAIR VALUE ---
    top_col1, top_col2 = st.columns(2)
    
    with top_col1:
        with st.container(border=True):
            st.markdown("#### 🏢 Dati Fondamentali")
            f_col1, f_col2, f_col5 = st.columns(3)
            f_col3, f_col4 = st.columns(2)
            with f_col1: st.metric("P/E Ratio", f"{info.get('trailingPE', 'N/A')}")
            with f_col2: st.metric("Debt/Equity", f"{info.get('debtToEquity', 'N/A')}")
            with f_col5: st.metric("Market Cap", format_market_cap(info.get('marketCap')))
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
                for model_name in ["Graham Number", "Multiples (P/E)", "DCF", "Peter Lynch", "Multiples (P/S)"]:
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
                    width="stretch",
                    column_config={
                        "Modello": st.column_config.TextColumn("Modello", width="medium"),
                        "Valore Stimato": st.column_config.TextColumn("Valore Stimato", width="small"),
                    }
                )
            else:
                st.warning("Dati Fair Value non disponibili per questo ticker.")

    # --- TARGET PRICE ANALISTI ---
    target_mean = info.get("targetMeanPrice")
    target_high = info.get("targetHighPrice")
    target_low = info.get("targetLowPrice")
    num_analysts = info.get("numberOfAnalystOpinions")
    
    if target_mean and not pd.isna(target_mean):
        with st.expander(f"🎯 Target Price Analisti (Media: {target_mean}$)", expanded=False):
            t_col1, t_col2, t_col3, t_col4 = st.columns(4)
            t_col1.metric("Target Basso", f"{target_low}$" if target_low else "N/A")
            t_col2.metric("Target Medio", f"{target_mean}$")
            t_col3.metric("Target Alto", f"{target_high}$" if target_high else "N/A")
            t_col4.metric("Numero di Analisti", f"{num_analysts}" if num_analysts else "N/A")
    else:
        with st.expander("🎯 Target Price Analisti (Dati non disponibili)", expanded=False):
            st.info("Nessun target price disponibile su Yahoo Finance per questo asset.")

    # --- TREND FONDAMENTALI ---
    with st.expander("📊 Trend Fondamentali (Ricavi e Utili)", expanded=False):
        fin_ann, fin_quart = get_financials_cached(selected_ticker)
        tab1, tab2 = st.tabs(["📅 Annuale", "📆 Trimestrale"])
        
        def plot_financials(df_fin, title):
            if df_fin is None or df_fin.empty:
                st.warning("Dati di bilancio non disponibili")
                return
            
            rev_key = 'Total Revenue' if 'Total Revenue' in df_fin.index else None
            inc_key = 'Net Income' if 'Net Income' in df_fin.index else None
            
            if not rev_key and not inc_key:
                st.warning("Dati di bilancio non disponibili")
                return
                
            plot_df = pd.DataFrame()
            if rev_key:
                plot_df['Total Revenue'] = df_fin.loc[rev_key]
            if inc_key:
                plot_df['Net Income'] = df_fin.loc[inc_key]
                
            plot_df = plot_df.dropna(how='all')
            if plot_df.empty:
                st.warning("Dati di bilancio non disponibili")
                return
                
            # Ordina cronologicamente
            plot_df = plot_df.sort_index()
            fig = px.bar(plot_df, barmode='group', title=title, 
                         color_discrete_map={'Total Revenue': '#64b5f6', 'Net Income': '#81c784'})
            fig.update_layout(template="plotly_dark", xaxis_title="", yaxis_title="Valore (USD)", legend_title="")
            st.plotly_chart(fig, width="stretch")

        with tab1:
            plot_financials(fin_ann, "Trend Annuale")
        with tab2:
            plot_financials(fin_quart, "Trend Trimestrale")

    # --- CHART WITH INDICATORS ---
    st.divider()
    c_tog1, _ = st.columns([1, 3])
    show_strategy_signals = c_tog1.toggle("🎯 Sovrapponi Segnali Strategia su Grafico", value=True)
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
        
    has_volume = 'Volume' in df.columns and df['Volume'].sum() > 0
    rows = 2 if has_volume else 1
    row_heights = [0.8, 0.2] if has_volume else [1.0]
    subplot_titles = ["Price Action", "Volume"] if has_volume else ["Price Action"]
    
    if "RSI" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("RSI")
    if "MACD" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("MACD")
    if "Stochastic" in active_indicators: rows += 1; row_heights.append(0.2); subplot_titles.append("Stochastic")
        
    total_h = sum(row_heights)
    row_heights = [h/total_h for h in row_heights]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=row_heights, subplot_titles=subplot_titles)
    
    # 1. Price
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name=selected_ticker), row=1, col=1)
    
    # 2. Volume
    if has_volume:
        colors = ['red' if df['Open'].iloc[j] > df['Close'].iloc[j] else 'green' for j in range(len(df))]
        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=colors, name='Volume'), row=2, col=1)
    
    # --- HISTORICAL FAIR VALUE BAND (Step-Line) ---
    if not hist_fv.empty:
        hist_fv_clean = hist_fv.dropna(subset=['Historical_FV'])
        # Truncate Historical FV to strictly match price data boundaries
        if not hist_fv_clean.empty and not df.empty:
            hist_fv_clean = hist_fv_clean[(hist_fv_clean['Date'] >= df.index.min()) & (hist_fv_clean['Date'] <= df.index.max())]
            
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
             if 'show_manual_fibo' in locals() and show_manual_fibo:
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
        
    # --- AUTO FIBONACCI ALGORITHM ---
    if auto_fibo:
        try:
            if not df.empty:
                max_price = df['High'].max()
                min_price = df['Low'].min()
                diff = max_price - min_price
                
                fibo_levels = {
                    "0% (Massimo)": max_price,
                    "23.6%": max_price - 0.236 * diff,
                    "38.2%": max_price - 0.382 * diff,
                    "50.0%": max_price - 0.5 * diff,
                    "61.8% (Golden Ratio)": max_price - 0.618 * diff,
                    "78.6%": max_price - 0.786 * diff,
                    "100% (Minimo)": min_price
                }
                
                for label, price in fibo_levels.items():
                    if "50.0%" in label or "61.8%" in label:
                        color = "gold"
                        width = 2
                        dash = "solid"
                        opacity = 1.0
                    else:
                        color = "rgba(255, 255, 255, 0.5)"
                        width = 1.5
                        dash = "dash"
                        opacity = 0.5

                    fig.add_hline(
                        y=price, 
                        line_dash=dash, 
                        line_color=color, 
                        line_width=width, 
                        row=1, col=1, 
                        annotation_text=f"{label}", 
                        annotation_position="top left",
                        opacity=opacity
                    )
        except Exception as e:
            pass

    # --- ALGORITHMIC PATTERN SCANNER ---
    df = finance_logic.scan_patterns(df)
    
    # Bullish Patterns (Offset Low by 0.98)
    if 'show_bull_eng' in locals() and show_bull_eng:
        bull_eng = df[df['Bull_Engulfing'] == True]
        if not bull_eng.empty:
            fig.add_trace(go.Scatter(x=bull_eng.index, y=bull_eng['Low'] * 0.98, mode='text', text='🟢', textposition='bottom center', showlegend=False, name='Bull Engulfing', hoverinfo='skip'), row=1, col=1)

    if 'show_hammer' in locals() and show_hammer:
        hammer = df[df['Hammer'] == True]
        if not hammer.empty:
            fig.add_trace(go.Scatter(x=hammer.index, y=hammer['Low'] * 0.98, mode='text', text='🔨', textposition='bottom center', showlegend=False, name='Hammer', hoverinfo='skip'), row=1, col=1)

    # Bearish Patterns (Offset High by 1.02)
    if 'show_bear_eng' in locals() and show_bear_eng:
        bear_eng = df[df['Bear_Engulfing'] == True]
        if not bear_eng.empty:
            fig.add_trace(go.Scatter(x=bear_eng.index, y=bear_eng['High'] * 1.02, mode='text', text='🔴', textposition='top center', showlegend=False, name='Bear Engulfing', hoverinfo='skip'), row=1, col=1)

    if 'show_star' in locals() and show_star:
        star = df[df['Shooting_Star'] == True]
        if not star.empty:
            fig.add_trace(go.Scatter(x=star.index, y=star['High'] * 1.02, mode='text', text='🌠', textposition='top center', showlegend=False, name='Shooting Star', hoverinfo='skip'), row=1, col=1)

    # --- pandas-ta Advanced Patterns (V22.0) ---
    # Bullish (Low * 0.98)
    if 'show_morning_star' in locals() and show_morning_star:
        pts = df[df['Morning_Star'] != 0]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts.index, y=pts['Low'] * 0.98, mode='text', text='🌅', textposition='bottom center', showlegend=False, name='Morning Star', hoverinfo='skip'), row=1, col=1)
            
    if 'show_piercing' in locals() and show_piercing:
        pts = df[df['Piercing'] != 0]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts.index, y=pts['Low'] * 0.98, mode='text', text='↗️', textposition='bottom center', showlegend=False, name='Piercing Line', hoverinfo='skip'), row=1, col=1)

    # Bearish (High * 1.02)
    if 'show_evening_star' in locals() and show_evening_star:
        pts = df[df['Evening_Star'] != 0]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts.index, y=pts['High'] * 1.02, mode='text', text='🌑', textposition='top center', showlegend=False, name='Evening Star', hoverinfo='skip'), row=1, col=1)
            
    if 'show_dark_cloud' in locals() and show_dark_cloud:
        pts = df[df['Dark_Cloud'] != 0]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts.index, y=pts['High'] * 1.02, mode='text', text='🌩️', textposition='top center', showlegend=False, name='Dark Cloud Cover', hoverinfo='skip'), row=1, col=1)

    # Neutral/Compression (Low * 0.98)
    if 'show_inside_bar' in locals() and show_inside_bar:
        pts = df[df['Inside_Bar'] != 0]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts.index, y=pts['Low'] * 0.98, mode='text', text='🗜️', textposition='bottom center', showlegend=False, name='Inside Bar', hoverinfo='skip'), row=1, col=1)

    # --- STRATEGY ENGINE SIGNALS ---
    if 'show_strategy_signals' in locals() and show_strategy_signals:
        sig_key = f"bt_signals_{selected_ticker}"
        if sig_key in st.session_state:
            df_sig = st.session_state[sig_key]
            # Overlay solo per la porzione di date visualizzata nel grafico corrente (che potrebbe essere filtrata da history es. 6mo)
            df_sig_vis = df_sig.loc[df_sig.index.isin(df.index)]
            
            has_signals = False
            if 'Buy_Signal' in df_sig_vis.columns:
                buys = df_sig_vis[df_sig_vis['Buy_Signal'] == True]
                if not buys.empty:
                    has_signals = True
                    fig.add_trace(go.Scatter(x=buys.index, y=buys['Low'] * 0.95, mode='text', text='🔼', textposition='bottom center', textfont=dict(color='#00FF00', size=24), showlegend=False, name='Buy Signal Strategy', hoverinfo='skip'), row=1, col=1)
            
            if 'Exit_Signal' in df_sig_vis.columns:
                exits = df_sig_vis[df_sig_vis['Exit_Signal'] == True]
                if not exits.empty:
                    has_signals = True
                    fig.add_trace(go.Scatter(x=exits.index, y=exits['High'] * 1.05, mode='text', text='🔽', textposition='top center', textfont=dict(color='#FF0000', size=24), showlegend=False, name='Exit Signal Strategy', hoverinfo='skip'), row=1, col=1)
                    
            if not has_signals:
                st.info("ℹ️ Nessun segnale generato dalla strategia in questa porzione di tempo o non ve ne sono del tutto. (I parametri della 'Tripla Confluenza' sono molto stringenti!)")
        else:
            st.warning("⚠️ Per vedere i segnali, corri prima la simulazione nel tab in alto ('Backtest Strategia') cliccando su 'Avvia Simulazione'.")



    fig.update_layout(
        height=900, 
        template="plotly_dark", 
        showlegend=False,
        font=dict(family="Arial, Helvetica, sans-serif", size=13),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        hovermode="x unified",
        modebar=dict(orientation='v'), # Vertical toolbar
        margin=dict(l=0, r=0, t=30, b=50) # Increased bottom margin for calendar
    )
    
    # --- X-AXIS HARD LOCK & CALENDAR FORMATTING ---
    if not df.empty:
        fig.update_xaxes(range=[df.index.min(), df.index.max()], rangeslider_visible=False)
        
        # Determine the id of the bottom-most x-axis
        last_x = f'xaxis{rows}' if rows > 1 else 'xaxis'
        fig.update_layout(
            margin=dict(l=0, r=0, t=30, b=80),  # extra space for dates
        )
        
        # Display elegant calendar explicitly on the bottom-most axis (last row)
        fig.update_xaxes(
            showticklabels=True, 
            tickformat='%d %b %Y',
            visible=True,
            row=rows, col=1
        )
        
        # User request: also show calendar exclusively between Price and Volume (row 1)
        if rows > 1:
            fig.update_xaxes(
                showticklabels=True, 
                tickformat='%d %b %Y',
                visible=True,
                row=1, col=1
            )
            
    else:
        fig.update_xaxes(rangeslider_visible=False)
    
    st.plotly_chart(
        fig, 
        width="stretch",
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
    
    # Prepare categories to scan
    categories_to_scan = {}
    for wl_name, wl_tickers in st.session_state.watchlists.items():
        if wl_tickers:
            categories_to_scan[f"📋 Watchlist: {wl_name}"] = wl_tickers
            
    # Add portfolio tickers if any
    port_tickers = []
    if 'portfolio' in st.session_state and hasattr(st.session_state.portfolio, 'columns') and 'Ticker' in st.session_state.portfolio.columns:
        port_tickers = st.session_state.portfolio['Ticker'].tolist()
    if port_tickers:
        categories_to_scan["💼 Portfolio Attuale"] = port_tickers
    
    if not categories_to_scan:
        st.info("No tickers found in Watchlists or Portfolio.")
    else:
        for cat_name, tickers in categories_to_scan.items():
            tickers = list(set(tickers))
            if not tickers: continue
            
            st.subheader(cat_name)
            
            with st.spinner(f"Aggiornamento indicatori e trend per {cat_name}..."):
                # Fetch Data
                scan_data = data_engine.get_data(tickers, period=scan_period, interval="1d")
                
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
                    # Dynamically size the table by removing the fixed height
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
                        height="content",
                        row_height=70
                    )
                else:
                    st.info(f"No sufficient data available for {cat_name}.")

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
    st.title("💼 Portfolio Management")
    
    port_type = st.radio("Tipo di Portafoglio", ["💼 Reale", "🧪 Virtuale"], horizontal=True)
    dict_key = "Real_Portfolios" if "Reale" in port_type else "Virtual_Portfolios"
    
    c_sub, c_gest = st.columns([3, 1])
    
    accounts = list(st.session_state.portfolios[dict_key].keys())
    if not accounts:
        selected_account = None
        c_sub.warning("Nessun conto disponibile. Creane uno.")
    else:
        selected_account = c_sub.selectbox("Seleziona Conto", accounts)
        
    with c_gest.popover("⚙️ Gestisci Conti"):
        new_acc = st.text_input("Nome Nuovo Conto")
        if st.button("Crea Nuovo Conto", width="stretch"):
            if new_acc and new_acc not in st.session_state.portfolios[dict_key]:
                st.session_state.portfolios[dict_key][new_acc] = {
                    "Descrizione": "Conto Manuale",
                    "Open_Positions": {},
                    "Closed_Trades": []
                }
                save_portfolios(st.session_state.portfolios)
                st.rerun()
                
    if selected_account:
        with st.expander("➕ Aggiungi Nuova Transazione", expanded=False):
            with st.form("new_transaction_form"):
                c1, c2 = st.columns(2)
                t_type = c1.radio("Tipo Operazione", ["Acquisto", "Vendita"], horizontal=True)
                t_ticker = c2.text_input("Ticker (es. AAPL, NVDA)").upper()
                
                c3, c4, c5, c6 = st.columns(4)
                t_date = c3.date_input("Data", datetime.date.today())
                t_qty = c4.number_input("Quantità (Shares)", min_value=0.0, step=0.01, format="%.4f")
                t_price = c5.number_input("Prezzo Eseguito", min_value=0.0, step=0.01, format="%.2f")
                t_fees = c6.number_input("Commissioni", min_value=0.0, step=0.01, format="%.2f")
                
                if st.form_submit_button("Submit Transazione"):
                    if t_ticker and t_qty > 0 and t_price > 0:
                        trans = {
                            "id": str(datetime.datetime.now().timestamp()),
                            "type": t_type,
                            "ticker": t_ticker,
                            "date": t_date.strftime("%Y-%m-%d"),
                            "quantity": t_qty,
                            "price": t_price,
                            "fees": t_fees
                        }
                        st.session_state.portfolios[dict_key][selected_account]["Closed_Trades"].append(trans)
                        save_portfolios(st.session_state.portfolios)
                        st.success("Transazione aggiunta con successo!")
                        st.rerun()
                    else:
                        st.error("Compila tutti i campi obbligatori (>0)")
                        
        # --- AUTO-ALLOCATION SCANNER ---
        if selected_account == "Algo_Strategia_Test_01":
            st.divider()
            st.markdown("### 🤖 Area Algo-Advisor (Auto-Allocazione)")
            st.caption("Esegue la strategia su tutti i ticker disponibili per la data odierna. Se trova un setup, alloca automaticamente in proporzione al fondo residuo e scala le risorse.")
            if st.button("🚀 Esegui Scansione Globale Watchlist & Alloca Capitale", type="primary", use_container_width=True):
                master_list = data_engine.get_master_ticker_list()
                
                # Chiama in causa le attuali regole di rischio
                ports = load_portfolios()
                algo_portfolio = ports.get("Virtual_Portfolios", {}).get("Algo_Strategia_Test_01")
                
                if not algo_portfolio:
                    st.error("Conto Virtuale 'Algo_Strategia_Test_01' non configurato a livello database!")
                else:
                    st.info(f"Avvio Scansione Massiva Vettoriale su {len(master_list)} Asset in corso...")
                    prog_bar = st.progress(0)
                    
                    strategy = se.Test01Strategy()
                    new_trades_count = 0
                    logs = []
                    
                    for idx, ticker in enumerate(master_list):
                        prog_bar.progress((idx + 1) / len(master_list))
                        
                        try:
                            # 1. Recupero Veloce CSV
                            d_dict = data_engine.get_data([ticker], period="1y", interval="1d")
                            if ticker not in d_dict or d_dict[ticker].empty:
                                continue
                            
                            df_bt = d_dict[ticker].copy()
                            if len(df_bt) < 30: continue
                            
                            # 2. Enrich: Pattern & Fair Value (Ultimo)
                            df_bt = finance_logic.scan_patterns(df_bt)
                            h_fv = valuation_engine.calculate_historical_fair_value(ticker)
                            fv_bt = h_fv.iloc[-1].get("Historical_FV") if not h_fv.empty else None
                            
                            # 3. Preparazione Standard
                            df_prep = strategy.prepare_data(df_bt)
                            if df_prep.empty: continue
                            
                            # 4. Fib Globale (1y max window)
                            max_p = df_prep['High'].max()
                            min_p = df_prep['Low'].min()
                            diff_p = max_p - min_p
                            f0 = max_p
                            f50 = max_p - 0.5 * diff_p
                            f618 = max_p - 0.618 * diff_p
                            f786 = max_p - 0.786 * diff_p
                            
                            # 5. Signal Engine Vettoriale (Troncato in fondo per la logica live)
                            df_sig = strategy.generate_signals(df_prep, fair_value=fv_bt, fibo_0=f0, fibo_50=f50, fibo_618=f618, fibo_786=f786)
                            if df_sig.empty: continue
                            
                            last_row = df_sig.iloc[-1]
                            last_date = df_sig.index[-1].strftime('%Y-%m-%d')
                            entry_price = last_row.get('Close', 0.0)
                            
                            # CHECK: Abbiamo un vero segnale oggi?
                            if last_row.get('Buy_Signal', False) == True:
                                current_cash = algo_portfolio["Settings"]["Current_Cash"]
                                risk_pct = algo_portfolio["Settings"].get("Max_Risk_Per_Trade_Pct", 1.0)
                                
                                # Pos Sizer Calcolo
                                shares, cost = finance_logic.calculate_position_size(
                                    capital=current_cash, 
                                    risk_pct=risk_pct, 
                                    entry_price=entry_price, 
                                    stop_loss=f786
                                )
                                
                                if shares > 0 and cost <= current_cash:
                                    trade_id = f"AUTO_TRADE_{ticker}_{str(datetime.datetime.now().timestamp())}"
                                    algo_portfolio["Settings"]["Current_Cash"] -= cost
                                    algo_portfolio["Open_Positions"][trade_id] = {
                                        "Ticker": ticker,
                                        "Entry_Date": last_date,
                                        "Entry_Price": entry_price,
                                        "Shares": shares,
                                        "Invested_Amount": cost,
                                        "Stop_Loss": f786,
                                        "Take_Profit": f0
                                    }
                                    new_trades_count += 1
                                    logs.append(f"🟢 **{ticker}** | Setup Generato | ✅ Acquistate {shares} quote a €{entry_price:.2f} (Costo base: €{cost:.2f})")
                                else:
                                    logs.append(f"🔴 **{ticker}** | Setup Generato | ❌ Segnale Ignorato: Fondi insufficienti/Risk Mngmt (Costo: €{cost:.2f}, Cash: €{current_cash:.2f})")
                                    
                        except Exception as e:
                            pass # Silenziamo l'eccezione singola per procedere nel mass-scan
                            
                    prog_bar.empty()
                    
                    if new_trades_count > 0:
                        save_portfolios(ports)
                        st.session_state.portfolios = ports
                        st.success(f"🎉 Scansione completata! Aperti **{new_trades_count}** nuovi trade in base ai parametri di rischio.")
                    else:
                        st.info("Scansione completata. Nessuna nuova entrata tattica per la giornata odierna.")
                        
                    with st.expander("📝 Resoconto Operazioni", expanded=True):
                        if logs:
                            for log in logs: st.write(log)
                        else:
                            st.write("Nulla da riportare. Mercato calmo.")

        # Visualization Holdings
        st.subheader(f"Holdings: {selected_account}")
        transactions = st.session_state.portfolios[dict_key][selected_account].get("Closed_Trades", [])
        
        if transactions:
            holdings = {}
            for t in transactions:
                tk = t["ticker"]
                if tk not in holdings:
                    holdings[tk] = {"Quantity": 0.0, "Total_Cost": 0.0}
                
                qty = float(t["quantity"])
                price = float(t["price"])
                
                if t["type"] == "Acquisto":
                    holdings[tk]["Total_Cost"] += qty * price
                    holdings[tk]["Quantity"] += qty
                elif t["type"] == "Vendita":
                    # For average price reporting, simply reduce the total quantity
                    holdings[tk]["Quantity"] -= qty
            
            # Formatta per la visualizzazione aggregata
            rows = []
            for tk, data in holdings.items():
                if data["Quantity"] > 0.0001:  # ignore tiny fractions
                    avg_price = data["Total_Cost"] / (data["Total_Cost"] / price) if data["Total_Cost"] > 0 else 0
                    # Quick robust average logic based on total buy cost (assuming LIFO/FIFO not needed yet)
                    # To keep it simple, we just show average cost based on all purchases
                    # Recompute exactly:
                    total_bought = sum([float(tr["quantity"]) for tr in transactions if tr["ticker"]==tk and tr["type"]=="Acquisto"])
                    total_cost = sum([float(tr["quantity"])*float(tr["price"]) for tr in transactions if tr["ticker"]==tk and tr["type"]=="Acquisto"])
                    avg_entry = total_cost / total_bought if total_bought > 0 else 0
                    
                    rows.append({
                        "Ticker": tk,
                        "Quantità Totale": data["Quantity"],
                        "Prezzo Medio": avg_entry
                    })
            
            if rows:
                df_holdings = pd.DataFrame(rows)
                st.dataframe(
                    df_holdings,
                    column_config={
                        "Ticker": st.column_config.TextColumn("Ticker", width="medium"),
                        "Quantità Totale": st.column_config.NumberColumn("Quantità Totale", format="%.4f"),
                        "Prezzo Medio": st.column_config.NumberColumn("Prezzo Medio Acq.", format="%.2f")
                    },
                    hide_index=True,
                    width="stretch"
                )
            else:
                st.info("Nessuna posizione aperta (vendute tutte le quote).")
        else:
            st.info("Nessuna transazione registrata in questo conto.")


# --- PAGE: INDICI & MACRO ---
elif page == "Indici & Macro":
    st.title("🌍 Indici & Macro")
    
    # 1. Global Controls
    col_time, col_type = st.columns(2)
    macro_period = col_time.selectbox("Timeframe", ["1mo", "3mo", "6mo", "1y", "5y"], index=3)
    macro_chart_type = col_type.radio("Tipo Grafico", ["Candele", "Linea"], horizontal=True)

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
            try:
                data = data_engine.get_data(list(indices.values()), period=macro_period, interval="1d")
            except Exception as e:
                st.warning(f"Errore generale: {e}")
                data = {}
        
        cols = st.columns(3)
        for i, (name, ticker) in enumerate(indices.items()):
            with cols[i % 3]:
                if ticker in data and not data[ticker].empty:
                    df = data[ticker]
                    try:
                        # Assicuriamoci di estrarre valori scalari (float)
                        last_val = df['Close'].iloc[-1]
                        if hasattr(last_val, 'iloc'): last_val = last_val.iloc[0]
                        last = float(last_val)
                        
                        prev_val = df['Close'].iloc[-2] if len(df) > 1 else last
                        if hasattr(prev_val, 'iloc'): prev_val = prev_val.iloc[0]
                        prev = float(prev_val)
                        
                        delta = last - prev
                        pct = (delta / prev) * 100 if prev != 0 else 0
                        st.metric(label=name, value=f"{last:,.2f}", delta=f"{pct:.2f}%")
                    except Exception as calc_err:
                        st.error(f"Errore calcolo {name}: {calc_err}")
                    
                    # Plotly Chart
                    has_volume = 'Volume' in df.columns and df['Volume'].sum() > 0
                    
                    rows = 2 if has_volume else 1
                    row_heights = [0.8, 0.2] if has_volume else [1.0]
                    
                    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=row_heights)
                    
                    if macro_chart_type == "Candele":
                        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name=name), row=1, col=1)
                    else:
                        fig.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', line=dict(color='#64b5f6', width=2), name=name), row=1, col=1)
                        
                    if has_volume:
                        colors = ['red' if df['Open'].iloc[j] > df['Close'].iloc[j] else 'green' for j in range(len(df))]
                        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=colors, name='Volume'), row=2, col=1)
                        
                    fig.update_layout(
                        height=400, template="plotly_dark", showlegend=False,
                        margin=dict(l=0, r=0, t=20, b=0),
                        xaxis_rangeslider_visible=False
                    )
                    st.plotly_chart(fig, width="stretch", config={'displayModeBar': False})
                else:
                    st.warning(f"{name}: Dati non disponibili")

    with tab2:
        st.subheader("Forex, Crypto & Commodities")
        assets = {
            "EUR/USD": "EURUSD=X", "USD/JPY": "USDJPY=X", 
            "Bitcoin": "BTC-USD", "Ethereum": "ETH-USD", 
            "Gold": "GC=F", "Oil (WTI)": "CL=F"
        }
        with st.spinner("Fetching asset data..."):
            try:
                data2 = data_engine.get_data(list(assets.values()), period=macro_period, interval="1d")
            except Exception as e:
                st.warning(f"Errore generale: {e}")
                data2 = {}
                
        cols2 = st.columns(2)
        for i, (name, ticker) in enumerate(assets.items()):
            with cols2[i % 2]:
                if ticker in data2 and not data2[ticker].empty:
                    df = data2[ticker]
                    try:
                        # Assicuriamoci di estrarre valori scalari (float)
                        last_val = df['Close'].iloc[-1]
                        if hasattr(last_val, 'iloc'): last_val = last_val.iloc[0]
                        last = float(last_val)
                        
                        prev_val = df['Close'].iloc[-2] if len(df) > 1 else last
                        if hasattr(prev_val, 'iloc'): prev_val = prev_val.iloc[0]
                        prev = float(prev_val)
                        
                        delta = last - prev
                        pct = (delta / prev) * 100 if prev != 0 else 0
                        st.metric(label=name, value=f"{last:,.2f}", delta=f"{pct:.2f}%")
                    except Exception as calc_err:
                        st.error(f"Errore calcolo {name}: {calc_err}")
                    
                    # Plotly Chart
                    has_volume = 'Volume' in df.columns and df['Volume'].sum() > 0
                    
                    rows = 2 if has_volume else 1
                    row_heights = [0.8, 0.2] if has_volume else [1.0]
                    
                    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=row_heights)
                    
                    if macro_chart_type == "Candele":
                        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name=name), row=1, col=1)
                    else:
                        fig.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', line=dict(color='#ffd54f', width=2), name=name), row=1, col=1)
                        
                    if has_volume:
                        colors = ['red' if df['Open'].iloc[j] > df['Close'].iloc[j] else 'green' for j in range(len(df))]
                        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], marker_color=colors, name='Volume'), row=2, col=1)
                        
                    fig.update_layout(
                        height=400, template="plotly_dark", showlegend=False,
                        margin=dict(l=0, r=0, t=20, b=0),
                        xaxis_rangeslider_visible=False
                    )
                    st.plotly_chart(fig, width="stretch", config={'displayModeBar': False})
                else:
                    st.warning(f"{name}: Dati non disponibili")


# --- PAGE: CLOUD SYNC ---
elif page == "⚙️ Impostazioni Globali":
    st.title("⚙️ Impostazioni Globali e Manutenzione")
    st.markdown("""
    Pannello di controllo per le preferenze generali della piattaforma.
    Queste impostazioni vengono applicate in tempo reale sia all'interfaccia 
    che al motore di sincronizzazione dati in background.
    """)
    
    with st.container(border=True):
        st.subheader("⏱️ Intervallo di Aggiornamento Dati")
        st.markdown(f"Attualmente impostato a: **{refresh_minutes} minuti**")
        
        new_refresh = st.slider(
            "Seleziona ogni quanti minuti l'app deve riscaricare i dati recenti e ricaricare la pagina:",
            min_value=1, 
            max_value=60, 
            value=refresh_minutes,
            step=1
        )
        
        if st.button("Salva Impostazione", type="primary"):
            global_settings["auto_refresh_minutes"] = new_refresh
            save_settings(global_settings)
            st.success(f"Impostazione salvata! La pagina si aggiornerà ogni {new_refresh} minuti.")
            st.rerun()

        st.caption("Nota: Il demone in background scaricherà aggiornamenti dai provider dati esatti al termine di questo conto alla rovescia, e Streamlit farà refresh dell'interfaccia simultaneamente.")
        
    st.subheader("Dati in Cache Locali")
    files = sorted([f for f in os.listdir(data_engine.CACHE_DIR) if f.endswith('.csv')], reverse=True)
    if files:
        file_df = pd.DataFrame([
            {"File": f, "Size (KB)": round(os.path.getsize(os.path.join(data_engine.CACHE_DIR, f))/1024, 1), 
             "Last Mod": datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(data_engine.CACHE_DIR, f))).strftime("%Y-%m-%d %H:%M")}
            for f in files[:20]
        ])
        st.table(file_df)
        if len(files) > 20:
            st.caption(f"Mostrando ultimi 20 di {len(files)} file csv.")
    else:
        st.info("La cache CSV è vuota.")
