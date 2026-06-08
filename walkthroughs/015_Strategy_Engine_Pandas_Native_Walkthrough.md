# 015: Indipendenza del Motore Algoritmico (Rimozione Pandas-TA)

La fase di ottimizzazione del codice si è spinta verso l'eliminazione totale della dipendenza `pandas-ta`. Questa libreria è stata rimossa a causa dei forti vincoli di versione (richiede Python 3.12+ e genera ModuleNotFoundError su molte macchine target).

## 1. Migrazione Vettoriale Nativa in `strategy_engine.py`

Il metodo `prepare_data` della nostra `BaseStrategy` (e nello specifico in `Test01Strategy`) è stato rivoluzionato. Invece di delegare i calcoli complessi a pacchetti esterni, l'engine ora ricorre esclusivamente a primitive matematiche della libreria standard `pandas`.

### A. Simple Moving Average dei Volumi
L'analisi dello spike volumetrico è calcolata tramite il rolling core:
```python
df['Vol_SMA_20'] = df['Volume'].rolling(window=20).mean()
```

### B. Smoothing MACD & Histogram
La differenza tra le due Exponential Moving Averages (EMA 12 e EMA 26) viene estratta nativamente avvalendosi dell'impostazione `adjust=False` su `ewm()`, in esatta aderenza alla formula di origine:
```python
ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
macd_line = ema_12 - ema_26
signal_line = macd_line.ewm(span=9, adjust=False).mean()
df['MACD_Hist'] = macd_line - signal_line
```

### C. Relative Strength Index (RSI 14) di Wilder
Anche la complessa logica smoothed dell'RSI ideata da J. Welles Wilder Jr. è stata replicata manualmente separando i differenziali positivi (`gain`) da quelli negativi (`loss`) e applicando il parametro `alpha=1/14`:
```python
delta = df['Close'].diff()
gain = delta.where(delta > 0, 0.0)
loss = -delta.where(delta < 0, 0.0)
avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()
rs = avg_gain / avg_loss
df['RSI_14'] = 100 - (100 / (1 + rs))
```

## 2. Risultati della Refactor

> [!TIP]
> **Performance e Portabilità**
> Rimuovendo i wrapper di `pandas-ta`, abbiamo eliminato il collo di bottiglia del package resolution e garantito la piena operatività su un range più vasto di server virtuali di calcolo.  

Inoltre, il file `features_summary.txt` è stato corretto coerentemente, in maniera da documentare il passaggio ai calcoli "pandas-native" come vera feature fondante della dashboard. L'architettura non necessita più di package fantasma per la tripla confluenza quantitativa.
