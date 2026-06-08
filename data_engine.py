import yfinance as yf
import pandas as pd
import os
import datetime
import json
import streamlit as st

CACHE_DIR = "data_cache"
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

def get_master_ticker_list():
    """Returns a unified list of all tickers required by the dashboard."""
    tickers = {"^GSPC", "^IXIC", "GC=F", "CL=F", "EURUSD=X", "BTC-USD"}
    try:
        if os.path.exists("watchlists.json"):
            with open("watchlists.json", "r") as f:
                watchlists = json.load(f)
                for wl in watchlists.values():
                    tickers.update(wl)
    except Exception:
        pass
    return list({t for t in tickers if t and isinstance(t, str)})

def is_prices_cache_fresh(ticker, max_age_seconds=15 * 60):
    """Checks if the unified price cache for a ticker exists and is fresh."""
    import time
    safe_ticker = ticker.replace("^", "__").replace("=", "___")
    filepath = os.path.join(CACHE_DIR, f"{safe_ticker}_prices.csv")
    if os.path.exists(filepath):
        if time.time() - os.path.getmtime(filepath) <= max_age_seconds:
            return True
    return False

def slice_dataframe_by_period(df, period):
    """Slices a DataFrame to the requested yfinance period string."""
    if df.empty: return df
    days_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365, "2y": 730, "5y": 1825}
    if period in days_map:
        cutoff = pd.to_datetime(datetime.datetime.now() - datetime.timedelta(days=days_map[period]))
        if df.index.tz is not None:
            cutoff = cutoff.tz_localize(df.index.tz)
        # Use .copy() to avoid SettingWithCopyWarning warnings downstream
        return df[df.index >= cutoff].copy()
    return df


def migrate_legacy_cache():
    """
    Migrates files from old naming convention (e.g. GSPC_1y_1d.csv) 
    to new convention (e.g. __GSPC_1y_1d.csv) if they contain symbols like ^ or =.
    """
    import glob
    files = glob.glob(os.path.join(CACHE_DIR, "*.csv"))
    for f in files:
        filename = os.path.basename(f)
        # Identify files that MIGHT be legacy indices
        # Indices in our indices_dict start with ^ or end with =X
        # Previously they were saved without these.
        
        # We only migrate if the file follows the pattern but doesn't have the __ prefix for indices
        # Let's target specific problematic ones like GSPC, IXIC, DJI, RUT, VIX, GDAXI, etc.
        legacy_map = {
            "GSPC": "__GSPC", "IXIC": "__IXIC", "DJI": "__DJI", "RUT": "__RUT", 
            "VIX": "__VIX", "GDAXI": "__GDAXI", "N225": "__N225", "NSEI": "__NSEI",
            "EURUSDX": "EURUSD___X", "USDJPYX": "USDJPY___X"
        }
        
        for old_start, new_start in legacy_map.items():
            if filename.startswith(old_start + "_") and not filename.startswith("__"):
                new_filename = filename.replace(old_start, new_start, 1)
                new_path = os.path.join(CACHE_DIR, new_filename)
                if not os.path.exists(new_path):
                    try:
                        os.rename(f, new_path)
                    except: pass

# Run migration on load
migrate_legacy_cache()

def get_data(tickers, period="1y", interval="1d"):
    """
    Fetches historical data for the given tickers with local caching and offline fallback.
    """
    data = {}
    if not tickers:
        return data
        
    for ticker in tickers:
        # Better sanitization: replace ^ and = with double underscore for recovery
        safe_ticker = ticker.replace("^", "__").replace("=", "___")
        if interval == "1d":
            file_path = os.path.join(CACHE_DIR, f"{safe_ticker}_prices.csv")
            dl_period = "5y"
        else:
            file_path = os.path.join(CACHE_DIR, f"{safe_ticker}_{period}_{interval}.csv")
            dl_period = period
        
        try:
            needs_download = True
            if interval == "1d" and is_prices_cache_fresh(ticker):
                needs_download = False
                
            if needs_download:
                # Tenta il download (Rete OK)
                df = yf.download(ticker, period=dl_period, interval=interval, progress=False)
                
                # Se yfinance restituisce un MultiIndex (nuove versioni), appiattiamo
                if isinstance(df.columns, pd.MultiIndex):
                    # Cerchiamo di capire quale livello contiene i nomi delle metriche (Close, Open...)
                    if ticker in df.columns.get_level_values(0):
                        df.columns = df.columns.get_level_values(1)
                    else:
                        df.columns = df.columns.get_level_values(0)
                
                # Rimuoviamo eventuali colonne duplicate se presenti
                df = df.loc[:, ~df.columns.duplicated()]
                
                if not df.empty:
                    # Salva sovrascrivendo il file locale
                    df.to_csv(file_path)
                    data[ticker] = slice_dataframe_by_period(df, period) if interval == "1d" else df
                else:
                    # Se il download è vuoto, proviamo comunque il fallback locale
                    raise ValueError("Downloaded DataFrame is empty")
            else:
                # Simula un fallback per forzare il blocco except se fallisce a leggere
                raise Exception("Fresh cache available, read from fallback")

        except Exception as e:
            # Logica fallback (Offline, Errore API, o Cache Fresca)
            is_intentional_read = str(e) == "Fresh cache available, read from fallback"
            if os.path.exists(file_path):
                try:
                    # Caricamento robusto: impostiamo l'indice e forziamo datetime
                    df_local = pd.read_csv(file_path, index_col=0, parse_dates=True)
                    if not df_local.empty:
                        # Assicuriamoci che l'indice sia un DatetimeIndex
                        if not isinstance(df_local.index, pd.DatetimeIndex):
                            df_local.index = pd.to_datetime(df_local.index)
                        
                        # Ordiniamo per data
                        df_local.sort_index(inplace=True)
                        
                        data[ticker] = slice_dataframe_by_period(df_local, period) if interval == "1d" else df_local
                        
                        # Visualizza toast solo se siamo in vero offline (e non se è una cache fresca)
                        if not is_intentional_read:
                            st.toast(f"Offline: Dati locali per {ticker} ({period})", icon="⚠️")
                    else:
                        st.error(f"Errore: Il file cache per {ticker} è vuoto.")
                except Exception as cache_err:
                    st.error(f"Errore nella lettura della cache per {ticker}: {cache_err}")
            else:
                st.error(f"Impossibile scaricare {ticker} e nessuna cache locale disponibile.")
                
    return data

def sync_all_data(watchlists, portfolios, indices_dict, progress_callback=None):
    """
    Downloads and caches data for all tickers in watchlists, portfolios, and indices.
    """
    all_tickers = set()
    
    # Collect from watchlists
    for tickers in watchlists.values():
        all_tickers.update(tickers)
        
    # Collect from portfolios
    for dict_key in ["Real", "Virtual"]:
        for acc_name, transactions in portfolios.get(dict_key, {}).items():
            for t in transactions:
                all_tickers.add(t["ticker"])
                
    # Collect from indices and forex
    all_tickers.update(indices_dict.values())
    
    # Filter out empty strings
    all_tickers = {t for t in all_tickers if t and isinstance(t, str)}
    
    periods = ["1mo", "3mo", "6mo", "1y", "5y"]
    total_steps = len(all_tickers) * len(periods)
    current_step = 0
    
    for i, ticker in enumerate(all_tickers):
        for period in periods:
            current_step += 1
            if progress_callback:
                progress_callback(current_step / total_steps, f"Sincronizzazione {ticker} ({period})...")
            
            # Use get_data to download and cache
            get_data([ticker], period=period, interval="1d")
            
    return len(all_tickers)

def background_sync_worker():
    """
    Background worker that updates cached files older than the user-defined auto-refresh minutes.
    Reads global settings dynamically on each iteration.
    """
    import time
    
    SETTINGS_FILE = "settings.json"
    
    last_sync_time = 0
    
    while True:
        try:
            # Posi the default
            refresh_minutes = 15
            if os.path.exists(SETTINGS_FILE):
                try:
                    with open(SETTINGS_FILE, "r") as f:
                        s = json.load(f)
                        refresh_minutes = s.get("auto_refresh_minutes", 15)
                except Exception:
                    pass
            
            current_time = time.time()
            
            # Check if interval elapsed
            if current_time - last_sync_time >= refresh_minutes * 60:
                current_tickers = get_master_ticker_list()
                for ticker in current_tickers:
                    safe_ticker = ticker.replace("^", "__").replace("=", "___")
                    filepath_prices = os.path.join(CACHE_DIR, f"{safe_ticker}_prices.csv")
                    filepath_fundamentals = os.path.join(CACHE_DIR, f"{safe_ticker}_fundamentals.json")
                    
                    # Aggiorna Prezzi (se vecchio di refresh_minutes o inesistente)
                    if not os.path.exists(filepath_prices) or (time.time() - os.path.getmtime(filepath_prices) > refresh_minutes * 60):
                        try:
                            df = yf.download(ticker, period="5y", interval="1d", progress=False)
                            if not df.empty:
                                if isinstance(df.columns, pd.MultiIndex):
                                    if ticker in df.columns.get_level_values(0):
                                        df.columns = df.columns.get_level_values(1)
                                    else:
                                        df.columns = df.columns.get_level_values(0)
                                df = df.loc[:, ~df.columns.duplicated()]
                                df.to_csv(filepath_prices)
                        except Exception:
                            pass
                    
                    # Aggiorna Fondamentali e Bilanci (se vecchi di 24 ore o inesistenti)
                    if not os.path.exists(filepath_fundamentals) or (time.time() - os.path.getmtime(filepath_fundamentals) > 86400):
                        try:
                            t = yf.Ticker(ticker)
                            info = t.info
                            with open(filepath_fundamentals, "w") as f:
                                json.dump({"info": info}, f)
                        except Exception:
                            pass
                
                last_sync_time = time.time()
                            
        except Exception:
            pass
            
        # Wait a short burst before next settings check
        time.sleep(10)

def get_exchange_rate(pair="EURUSD=X", period="1y", interval="1d"):
    """
    Fetches the specific exchange rate data.
    """
    # Reuse get_data for caching consistency
    data = get_data([pair], period=period, interval=interval)
    if pair in data:
        return data[pair]
    return pd.DataFrame()

def get_ticker_info(ticker):
    """
    Fetches fundamental data for a single ticker.
    """
    safe_ticker = ticker.replace("^", "__").replace("=", "___")
    filepath = os.path.join(CACHE_DIR, f"{safe_ticker}_fundamentals.json")
    
    if os.path.exists(filepath):
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
                return data.get("info", {})
        except Exception:
            pass
            
    # Fallback
    try:
        t = yf.Ticker(ticker)
        return t.info
    except Exception as e:
        print(f"Error fetching info for {ticker}: {e}")
        return {}

