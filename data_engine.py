import yfinance as yf
import pandas as pd
import os
import datetime

CACHE_DIR = "data_cache"
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

def get_data(tickers, period="1y", interval="1d"):
    """
    Fetches historical data for the given tickers with local caching.
    """
    data = {}
    if not tickers:
        return data
        
    for ticker in tickers:
        # Sanitize ticker for filename (e.g. ^GSPC -> GSPC) - though ^ works on most FS, keep simpler if needed.
        safe_ticker = ticker.replace("^", "").replace("=", "")
        file_path = os.path.join(CACHE_DIR, f"{safe_ticker}_{period}_{interval}.csv")
        loaded = False
        
        # Check cache
        if os.path.exists(file_path):
            mtime = os.path.getmtime(file_path)
            mdate = datetime.datetime.fromtimestamp(mtime).date()
            today = datetime.date.today()
            
            # Load if modified today (or you could check if market is closed etc, but today is simple rule)
            if mdate == today:
                 try:
                     df = pd.read_csv(file_path, index_col=0, parse_dates=True)
                     if not df.empty:
                         data[ticker] = df
                         loaded = True
                 except Exception as e:
                     print(f"Cache load error for {ticker}: {e}")
        
        if not loaded:
            try:
                df = yf.download(ticker, period=period, interval=interval, progress=False)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                
                if not df.empty:
                    data[ticker] = df
                    df.to_csv(file_path)
            except Exception as e:
                print(f"Error fetching data for {ticker}: {e}")
            
    return data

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
    Fetches fundamental data for a single ticker. (No caching for now as per request scope, or could add simple json cache)
    """
    try:
        t = yf.Ticker(ticker)
        return t.info
    except Exception as e:
        print(f"Error fetching info for {ticker}: {e}")
        return {}
