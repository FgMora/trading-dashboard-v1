import yfinance as yf
import pandas as pd
import numpy as np
import math
import os
import json
import datetime

CACHE_FILE = "data_cache/fundamentals.json"
CACHE_EXPIRY_DAYS = 7

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading cache: {e}")
            return {}
    return {}

def save_cache(cache_data):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(cache_data, f)
    except Exception as e:
        print(f"Error saving cache: {e}")

def calculate_fair_value(ticker, force_refresh=False):
    """
    Calculates the Fair Value using an ensemble of 3 models:
    - Graham Number
    - Multiples (P/E)
    - Simplified DCF
    
    Returns a dictionary with the 3 estimates and the arithmetic mean.
    Uses local caching to avoid redundant yfinance calls.
    """
    cache = load_cache()
    
    # Check cache expiration
    if not force_refresh and ticker in cache:
        cached_info = cache[ticker]
        timestamp = cached_info.get("timestamp")
        if timestamp:
            try:
                cache_date = datetime.datetime.fromisoformat(timestamp)
                if (datetime.datetime.now() - cache_date).days < CACHE_EXPIRY_DAYS:
                    return cached_info.get("fair_values", {})
            except Exception:
                pass # Proceed to fetch if timestamp is invalid
                
    # Fetch from yfinance
    try:
        # Check if we have internet by attempting a quick low-timeout call or check info in cache
        # If we are in this block, we need to fetch. 
        # But if the user is offline, yf.Ticker(ticker).info will hang or fail.
        t = yf.Ticker(ticker)
        info = t.info
    except Exception as e:
        print(f"Error fetching fundamental data for {ticker}: {e}")
        # If fetch fails, try to use whatever we have in cache even if expired
        if ticker in cache:
            return cache[ticker].get("fair_values", {})
        return {}
        
    if not info:
        return {}

    estimates = {}
    valid_estimates = []

    # 1. Graham Number: sqrt(22.5 * EPS * Book Value)
    try:
        eps = info.get("trailingEps") or info.get("forwardEps")
        book_value = info.get("bookValue")
        if eps is not None and book_value is not None and eps > 0 and book_value > 0:
            graham = math.sqrt(22.5 * eps * book_value)
            estimates["Graham Number"] = round(graham, 2)
            valid_estimates.append(graham)
        else:
            estimates["Graham Number"] = None
    except Exception as e:
        print(f"Error calculating Graham Number for {ticker}: {e}")
        estimates["Graham Number"] = None

    # 2. Multiples (P/E base)
    try:
        forward_eps = info.get("forwardEps") or info.get("trailingEps")
        # Use trailing PE, forward PE, or conservative 15
        pe = info.get("trailingPE") or info.get("forwardPE") or 15.0
        if forward_eps is not None and pe is not None and forward_eps > 0 and pe > 0:
            multiples_value = forward_eps * pe
            estimates["Multiples (P/E)"] = round(multiples_value, 2)
            valid_estimates.append(multiples_value)
        else:
            estimates["Multiples (P/E)"] = None
    except Exception as e:
        print(f"Error calculating Multiples for {ticker}: {e}")
        estimates["Multiples (P/E)"] = None

    # 3. Simplified DCF
    try:
        fcf = info.get("freeCashflow")
        shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
        
        # Determine a prudent growth rate
        growth_rate = info.get("revenueGrowth") or info.get("earningsGrowth") or 0.05
        # Cap growth rate between 0% and 15% to be conservative
        growth_rate = min(max(float(growth_rate), 0.0), 0.15)
        
        if fcf is not None and shares is not None and fcf > 0 and shares > 0:
            fcf_per_share = fcf / shares
            discount_rate = 0.09 # 9% cost of capital (prudent)
            terminal_growth = 0.02 # 2% perpetual growth
            
            # Simple 5 year projection
            pv_fcf = 0
            current_fcf = fcf_per_share
            for i in range(1, 6):
                current_fcf *= (1 + growth_rate)
                pv_fcf += current_fcf / ((1 + discount_rate) ** i)
            
            # Terminal Value
            tv = (current_fcf * (1 + terminal_growth)) / (discount_rate - terminal_growth)
            pv_tv = tv / ((1 + discount_rate) ** 5)
            
            dcf_value = pv_fcf + pv_tv
            estimates["DCF"] = round(dcf_value, 2)
            valid_estimates.append(dcf_value)
        else:
            estimates["DCF"] = None
    except Exception as e:
        print(f"Error calculating DCF for {ticker}: {e}")
        estimates["DCF"] = None

    # 4. Peter Lynch Model: EPS * (Growth_Rate * 100) or using PEG
    try:
        eps = info.get("forwardEps") or info.get("trailingEps")
        # Growth expected (using revenue as proxy or PEG implied growth)
        growth_rate_pct = (info.get("revenueGrowth") or info.get("earningsGrowth") or 0.05) * 100
        
        if eps is not None and eps > 0 and growth_rate_pct > 0:
            lynch_val = eps * growth_rate_pct
            estimates["Peter Lynch"] = round(lynch_val, 2)
            valid_estimates.append(lynch_val)
        else:
            estimates["Peter Lynch"] = None
    except Exception as e:
        print(f"Error calculating Peter Lynch for {ticker}: {e}")
        estimates["Peter Lynch"] = None

    # 5. Price to Sales (P/S) Model
    try:
        revenue = info.get("totalRevenue")
        shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
        
        if revenue is not None and shares is not None and revenue > 0 and shares > 0:
            sales_per_share = revenue / shares
            # Fetch historical P/S if available, otherwise assume a conservative multiple (e.g. 2.0x for broad market)
            ps_multiple = info.get("priceToSalesTrailing12Months") or 2.0
            
            ps_val = sales_per_share * ps_multiple
            estimates["Multiples (P/S)"] = round(ps_val, 2)
            valid_estimates.append(ps_val)
        else:
            estimates["Multiples (P/S)"] = None
    except Exception as e:
        print(f"Error calculating P/S Model for {ticker}: {e}")
        estimates["Multiples (P/S)"] = None

    # Calculate Arithmetic Mean
    if valid_estimates:
        mean_fv = sum(valid_estimates) / len(valid_estimates)
        estimates["Fair Value"] = round(mean_fv, 2)
    else:
        estimates["Fair Value"] = None

    # Save to cache
    cache[ticker] = {
        "timestamp": datetime.datetime.now().isoformat(),
        "fair_values": estimates
    }
    save_cache(cache)

    return estimates

def calculate_historical_fair_value(ticker, force_refresh=False):
    """
    Calculates historical Fair Value based on quarterly data.
    Returns a DataFrame with columns: Date, Graham Number, Multiples (P/E), DCF, Historical_FV
    """
    safe_ticker = ticker.replace('^', '').replace('=', '')
    cache_file = f"data_cache/hist_fundamentals_{safe_ticker}.json"
    
    if not force_refresh and os.path.exists(cache_file):
        try:
            mtime = os.path.getmtime(cache_file)
            mdate = datetime.datetime.fromtimestamp(mtime).date()
            if (datetime.date.today() - mdate).days < CACHE_EXPIRY_DAYS:
                df = pd.read_json(cache_file)
                if 'Date' in df.columns:
                    df['Date'] = pd.to_datetime(df['Date'])
                    return df
        except Exception as e:
            print(f"Error loading hist cache for {ticker}: {e}")

    try:
        t = yf.Ticker(ticker)
        q_fin = t.quarterly_financials
        q_bs = t.quarterly_balance_sheet
        q_cf = t.quarterly_cashflow
        info = t.info
    except Exception as e:
        print(f"Error fetching historical fundamental data for {ticker}: {e}")
        # If fetch fails but we have a file, the cache check at the beginning already handled it.
        # If it reached here, it means cache file was missing or expired but we failed to fetch.
        # Fallback to loading existing cache even if expired if fetch fails
        if os.path.exists(cache_file):
             try:
                df = pd.read_json(cache_file)
                if 'Date' in df.columns:
                    df['Date'] = pd.to_datetime(df['Date'])
                    return df
             except: pass
        return pd.DataFrame()
        
    if q_fin.empty or q_bs.empty:
        return pd.DataFrame()
        
    pe = info.get("trailingPE") or info.get("forwardPE") or 15.0
    
    dates = []
    graham_list = []
    multiples_list = []
    dcf_list = []
    lynch_list = []
    ps_list = []
    fv_list = []
    
    # Intersect available columns (dates)
    available_dates = list(set(q_fin.columns).intersection(q_bs.columns))
    available_dates = sorted(available_dates)
    
    for d in available_dates:
        estimates = []
        
        eps_ann = None
        shares = None
        
        try:
            eps_q = None
            if 'Basic EPS' in q_fin.index: eps_q = q_fin.loc['Basic EPS', d]
            elif 'Diluted EPS' in q_fin.index: eps_q = q_fin.loc['Diluted EPS', d]
            eps_ann = eps_q * 4 if eps_q and not pd.isna(eps_q) else None
                
            equity = None
            if 'Stockholders Equity' in q_bs.index: equity = q_bs.loc['Stockholders Equity', d]
            elif 'Total Equity Gross Minority Interest' in q_bs.index: equity = q_bs.loc['Total Equity Gross Minority Interest', d]
                
            if 'Ordinary Shares Number' in q_bs.index: shares = q_bs.loc['Ordinary Shares Number', d]
            elif 'Basic Average Shares' in q_fin.index: shares = q_fin.loc['Basic Average Shares', d]
            
            # Graham
            graham_val = None
            if eps_ann and equity and shares and shares > 0 and eps_ann > 0 and equity > 0:
                bvps = equity / shares
                if bvps > 0:
                    graham_val = math.sqrt(22.5 * eps_ann * bvps)
                    estimates.append(graham_val)
            graham_list.append(graham_val)
            
            # Multiples
            multiples_val = None
            if eps_ann and eps_ann > 0 and pe > 0:
                multiples_val = eps_ann * pe
                estimates.append(multiples_val)
            multiples_list.append(multiples_val)
            
            # DCF
            dcf_val = None
            if not q_cf.empty and 'Free Cash Flow' in q_cf.index and d in q_cf.columns:
                fcf_q = q_cf.loc['Free Cash Flow', d]
                fcf_ann = fcf_q * 4 if fcf_q and not pd.isna(fcf_q) else None
                if fcf_ann and fcf_ann > 0 and shares and shares > 0:
                    fcf_per_share = fcf_ann / shares
                    growth_rate = 0.05
                    discount_rate = 0.09
                    terminal_growth = 0.02
                    current_fcf = fcf_per_share
                    pv_fcf = 0
                    for i in range(1, 6):
                        current_fcf *= (1 + growth_rate)
                        pv_fcf += current_fcf / ((1 + discount_rate) ** i)
                    tv = (current_fcf * (1 + terminal_growth)) / (discount_rate - terminal_growth)
                    pv_tv = tv / ((1 + discount_rate) ** 5)
                    dcf_val = pv_fcf + pv_tv
                    estimates.append(dcf_val)
            dcf_list.append(dcf_val)
            
            # Peter Lynch Model
            lynch_val = None
            if eps_ann and eps_ann > 0:
                growth_proxy = 5.0 # Assuming constant 5% proxy in history
                lynch_val = eps_ann * growth_proxy
                estimates.append(lynch_val)
            lynch_list.append(lynch_val)
            
            # P/S Multiple
            ps_val = None
            if 'Total Revenue' in q_fin.index and d in q_fin.columns:
                rev_q = q_fin.loc['Total Revenue', d]
                rev_ann = rev_q * 4 if rev_q and not pd.isna(rev_q) else None
                if rev_ann and rev_ann > 0 and shares and shares > 0:
                    ps_multiplier = 2.0 # Standard proxy multiple
                    ps_val = (rev_ann / shares) * ps_multiplier
                    estimates.append(ps_val)
            ps_list.append(ps_val)
            
        except Exception as e:
            print(f"Error calculating step {d}: {e}")
            graham_list.append(None)
            multiples_list.append(None)
            dcf_list.append(None)
            lynch_list.append(None)
            ps_list.append(None)

        mean_fv = sum(estimates) / len(estimates) if estimates else None
        dates.append(d)
        fv_list.append(mean_fv)
        
    hist_fv = pd.DataFrame({
        'Date': dates,
        'Graham Number': graham_list,
        'Multiples (P/E)': multiples_list,
        'DCF': dcf_list,
        'Peter Lynch': lynch_list,
        'Multiples (P/S)': ps_list,
        'Historical_FV': fv_list
    })
    
    hist_fv = hist_fv.sort_values('Date').reset_index(drop=True)
    
    try:
        os.makedirs("data_cache", exist_ok=True)
        temp_df = hist_fv.copy()
        temp_df['Date'] = temp_df['Date'].dt.strftime('%Y-%m-%d')
        temp_df.to_json(cache_file, orient='records')
    except Exception as e:
        print(f"Error saving hist cache for {ticker}: {e}")
        
    return hist_fv
