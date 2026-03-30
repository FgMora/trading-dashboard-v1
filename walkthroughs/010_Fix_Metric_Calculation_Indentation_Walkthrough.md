# Walkthrough 010: Fix Metric Calculation & Indentation

I have resolved the critical errors that occurred in the "Indici & Macro" page following the data engine update.

## Bug Fixes

### 1. ValueError: Ambiguous Series Truth Value
The dashboard was crashing with a `ValueError` during percentage change calculations. This was because `yfinance` sometimes returns data in a "MultiIndex" format (multiple levels of headers), causing pandas to return a list (Series) of prices instead of a single number.

**Fix implemented in `data_engine.py`:**
- Improved the logic to flatten MultiIndex columns, intelligently selecting the correct level.
- Added a de-duplication step to remove any redundant columns.

**Fix implemented in `app.py`:**
- Added a defensive "scalar check" that forces price values to be single floats before performing math.

### 2. IndentationError in app.py
A syntax error was introduced during the previous fix, preventing the application from starting.

**Fix implemented in `app.py`:**
- Corrected the indentation of the main display block in the "Major Indices" section.
- Proactively applied the same defensive logic and indentation fix to the "Forex, Crypto & Commodities" section for consistency.

## Verification
- **Application Startup**: Verified the app starts without `IndentationError`.
- **Indici & Macro Page**: Verified the "Global Indices" and "Forex/Crypto" tabs now display prices and percentages correctly without crashing.

## Files Modified
- [data_engine.py](file:///Users/francescogiuseppemorabito/Documents/trading-dashboard_V01/data_engine.py)
- [app.py](file:///Users/francescogiuseppemorabito/Documents/trading-dashboard_V01/app.py)
