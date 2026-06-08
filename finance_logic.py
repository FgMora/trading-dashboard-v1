import pandas as pd
import numpy as np
import math

def calculate_rsi(series, period=14):
    """
    Calculates the Relative Strength Index (RSI) manually.
    
    Args:
        series (pd.Series): Series of prices (usually 'Close').
        period (int): Lookback period.
        
    Returns:
        pd.Series: RSI values.
    """
    if len(series) < period:
        return pd.Series(index=series.index, dtype=float)
        
    delta = series.diff()
    
    # Separate gains and losses
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    
    # Calculate initial averages (SMMA - Smoothed Moving Average approach usually used in RSI)
    # The standard RSI formula uses a Wilder's Smoothing.
    # First avg uses simple mean, subsequent uses previous smoothed avg.
    
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi.squeeze()

def calculate_macd(series, fast=12, slow=26, signal=9):
    """
    Calculates MACD, Signal Line, and Histogram manually.
    
    Args:
        series (pd.Series): Close prices.
        fast (int): Fast EMA period.
        slow (int): Slow EMA period.
        signal (int): Signal line EMA period.
        
    Returns:
        pd.DataFrame: Contains 'MACD', 'MACD_Signal', 'MACD_Hist'.
    """
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    
    return pd.DataFrame({
        'MACD': macd_line.squeeze(),
        'MACD_Signal': signal_line.squeeze(),
        'MACD_Hist': histogram.squeeze()
    }, index=series.index)

def convert_currency_data(df, exchange_rate_df, target_currency="USD"):
    """
    Converts DataFrame OHLCV data to a target currency using exchange rate data.
    Assumes df is in a source currency that needs converting via exchange_rate_df.
    
    If converting EUR stock to USD using EURUSD=X:
    Price_USD = Price_EUR * ExChangeRate
    
    Args:
        df (pd.DataFrame): Stock data (e.g., LVMH in EUR).
        exchange_rate_df (pd.DataFrame): Exchange rate data (e.g., EURUSD=X).
    """
    # Align indices
    valid_data = df.join(exchange_rate_df['Close'].rename('Rate'), how='inner')
    
    converted = pd.DataFrame(index=valid_data.index)
    
    for col in ['Open', 'High', 'Low', 'Close']:
        if col in df.columns:
            converted[col] = valid_data[col] * valid_data['Rate']
            
    if 'Volume' in df.columns:
         converted['Volume'] = df['Volume'] # Volume doesn't change currency
         
    return converted

def calculate_volatility(series, window=252):
    """
    Calculates annualized volatility.
    """
    log_ret = np.log(series / series.shift(1))
    vol = log_ret.std() * np.sqrt(window)
    return vol

def calculate_sharpe_ratio(series, risk_free_rate=0.02, window=252):
    """
    Calculates annualized Sharpe Ratio.
    """
    log_ret = np.log(series / series.shift(1))
    if log_ret.std() == 0:
        return 0.0
    sharpe = (log_ret.mean() * window - risk_free_rate) / (log_ret.std() * np.sqrt(window))
    return sharpe

def calculate_momentum(series, window=50):
    """
    Calculates momentum as the rate of change over the window.
    """
    if len(series) < window:
        return 0.0
    return (series.iloc[-1] - series.iloc[-window]) / series.iloc[-window]

def calculate_correlation_matrix(data_dict):
    """
    Calculates correlation matrix of closing prices for multiple tickers.
    
    Args:
        data_dict: Dictionary {ticker: DataFrame}
    """
    # Extract Close series needed for correlation
    close_dict = {t: df['Close'] for t, df in data_dict.items() if not df.empty}
    if not close_dict:
        return pd.DataFrame()
        
    combined_df = pd.DataFrame(close_dict)
    return combined_df.corr()

def calculate_bollinger_bands(series, window=20, num_std=2):
    """
    Calculates Bollinger Bands.
    """
    sma = series.rolling(window=window).mean()
    std = series.rolling(window=window).std()
    upper = sma + (std * num_std)
    lower = sma - (std * num_std)
    return upper, lower

def calculate_ema(series, span):
    """
    Calculates Exponential Moving Average.
    """
    return series.ewm(span=span, adjust=False).mean()

def calculate_stochastic(df, k_period=14, d_period=3):
    """
    Calculates Stochastic Oscillator (K% and D%).
    """
    low_min = df['Low'].rolling(window=k_period).min()
    high_max = df['High'].rolling(window=k_period).max()
    
    k_percent = 100 * ((df['Close'] - low_min) / (high_max - low_min))
    d_percent = k_percent.rolling(window=d_period).mean()
    
    return k_percent, d_percent

def calculate_parabolic_sar(df, af=0.02, max_af=0.2):
    """
    Calculates Parabolic SAR (Simplified implementation).
    NOTE: Real PSAR is recursive and complex to vectorise perfectly. 
    This is a simplified iterative version.
    """
    high = df['High']
    low = df['Low']
    close = df['Close']
    
    psar = close.copy()
    psar_dir = 1 # 1 bull, -1 bear
    af_val = af
    ep = high.iloc[0] # extreme point
    psar.iloc[0] = low.iloc[0]
    
    for i in range(1, len(df)):
        prev_psar = psar.iloc[i-1]
        
        # Calculate current PSAR
        psar.iloc[i] = prev_psar + af_val * (ep - prev_psar)
        
        # Check reversal
        if psar_dir == 1:
            if low.iloc[i] < psar.iloc[i]:
                psar_dir = -1
                psar.iloc[i] = ep
                ep = low.iloc[i]
                af_val = af
            else:
                if high.iloc[i] > ep:
                    ep = high.iloc[i]
                    af_val = min(af_val + af, max_af)
        else:
            if high.iloc[i] > psar.iloc[i]:
                psar_dir = 1
                psar.iloc[i] = ep
                ep = high.iloc[i]
                af_val = af
            else:
                if low.iloc[i] < ep:
                    ep = low.iloc[i]
                    af_val = min(af_val + af, max_af)
                    
    return psar

def calculate_anchored_vwap(df, start_date):
    """
    Calculates Anchored VWAP starting from a specific date.
    Formula: Cumulative(Price * Volume) / Cumulative(Volume) from anchor point.
    """
    # Filter data from start_date
    mask = df.index >= pd.Timestamp(start_date)
    vwap_df = df.loc[mask].copy()
    
    if vwap_df.empty:
        return pd.Series(dtype=float)
        
    vwap_df['PV'] = vwap_df['Close'] * vwap_df['Volume']
    vwap_df['Cum_PV'] = vwap_df['PV'].cumsum()
    vwap_df['Cum_Vol'] = vwap_df['Volume'].cumsum()
    
    vwap_df['Anchored_VWAP'] = vwap_df['Cum_PV'] / vwap_df['Cum_Vol']
    
    # Reindex to match original df size (fill NaN for dates before anchor)
    full_series = vwap_df['Anchored_VWAP'].reindex(df.index)
    
    return full_series

def scan_patterns(df):
    """
    Vectorized algorithmic scanner for classical Candlestick Patterns.
    Adds boolean columns to the DataFrame for each detected pattern.
    """
    if df.empty or len(df) < 2:
        for p in ['Bull_Engulfing', 'Bear_Engulfing', 'Hammer', 'Shooting_Star']:
            df[p] = False
        return df

    # --- Engulfing Patterns ---
    prev_close = df['Close'].shift(1)
    prev_open = df['Open'].shift(1)
    
    df['Bull_Engulfing'] = (prev_close < prev_open) & \
                           (df['Close'] > df['Open']) & \
                           (df['Close'] >= prev_open) & \
                           (df['Open'] <= prev_close)

    df['Bear_Engulfing'] = (prev_close > prev_open) & \
                           (df['Close'] < df['Open']) & \
                           (df['Close'] <= prev_open) & \
                           (df['Open'] >= prev_close)
                           
    # --- Hammer & Shooting Star (Rejection Patterns) ---
    body = abs(df['Close'] - df['Open'])
    lower_wick = df[['Open', 'Close']].min(axis=1) - df['Low']
    upper_wick = df['High'] - df[['Open', 'Close']].max(axis=1)
    
    # Hammer: small body, long lower wick (>= 2x body), short upper wick
    df['Hammer'] = (lower_wick > 2 * body) & \
                   (upper_wick < body) & \
                   (body > 0) # Require some body
                   
    # Shooting Star: small body, long upper wick (>= 2x body), short lower wick
    df['Shooting_Star'] = (upper_wick > 2 * body) & \
                          (lower_wick < body) & \
                          (body > 0)

    # --- Manual Advanced Patterns (Replacing pandas-ta for robustness) ---
    midpoint_prev = (prev_open + prev_close) / 2
    
    # 1. Inside Bar
    df['Inside_Bar'] = ((df['High'] <= df['High'].shift(1)) & (df['Low'] >= df['Low'].shift(1))).astype(int)
    
    # 2. Piercing Line
    df['Piercing'] = ((prev_close < prev_open) & 
                      (df['Open'] < df['Low'].shift(1)) & 
                      (df['Close'] > midpoint_prev)).astype(int)
    
    # 3. Dark Cloud Cover
    df['Dark_Cloud'] = ((prev_close > prev_open) & 
                        (df['Open'] > df['High'].shift(1)) & 
                        (df['Close'] < midpoint_prev)).astype(int)
    
    # 4. Morning Star (Simplified 3-bar)
    p2_close = df['Close'].shift(2)
    p2_open = df['Open'].shift(2)
    p2_mid = (p2_open + p2_close) / 2
    df['Morning_Star'] = ((p2_close < p2_open) & 
                          (prev_close < p2_close) & 
                          (df['Close'] > p2_mid)).astype(int)
    
    # 5. Evening Star (Simplified 3-bar)
    df['Evening_Star'] = ((p2_close > p2_open) & 
                          (prev_close > p2_close) & 
                          (df['Close'] < p2_mid)).astype(int)

    # Fill NaN from shift() with False/0
    df[['Bull_Engulfing', 'Bear_Engulfing', 'Hammer', 'Shooting_Star']] = \
        df[['Bull_Engulfing', 'Bear_Engulfing', 'Hammer', 'Shooting_Star']].fillna(False)
        
    pattern_cols = ['Morning_Star', 'Evening_Star', 'Inside_Bar', 'Piercing', 'Dark_Cloud']
    df[pattern_cols] = df[pattern_cols].fillna(0)
        
        
    return df

def calculate_position_size(capital, risk_pct, entry_price, stop_loss):
    """
    Calculates the exact position size based on risk parameters.
    Returns: (shares_to_buy, cost_of_trade)
    """
    if entry_price <= stop_loss or capital <= 0 or risk_pct <= 0:
        return 0, 0.0
        
    risk_amount = capital * (risk_pct / 100.0)
    risk_per_share = entry_price - stop_loss
    
    if risk_per_share <= 0:
        return 0, 0.0
        
    shares_to_buy = math.floor(risk_amount / risk_per_share)
    cost_of_trade = shares_to_buy * entry_price
    
    return shares_to_buy, cost_of_trade
