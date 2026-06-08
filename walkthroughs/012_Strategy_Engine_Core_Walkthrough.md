# Piattaforma Modulare di Backtesting e Strategy Engine (V012)

In questo aggiornamento abbiamo centralizzato tutta la componente quantitativa dei test strategici all'interno di un nuovo core specializzato, pulito, e totalmente disaccoppiato dall'interfaccia utente (Streamlit) chiamato `strategy_engine.py`. Questo rende l'ambiente ideale per espansioni future o per processazioni asincrone.

## Il Vantaggio del Disaccoppiamento Matematico
Creando il nuovo file `strategy_engine.py`, i compiti sono ora nativamente separati:
1. **Streamlit (UI)** si occupa *solo* di visualizzare o raccogliere gli input.
2. **Strategy Engine (Math)** gestisce i calcoli pesanti (Indicatori MACD/Pattern/RSI) e la simulazione del tempo passato (Backtester) generano array di Pandas in pura matematica vettoriale.

> [!NOTE]
> Il nuovo modulo fa uso di controlli preventivi contro `NaN` e DataFrame vuoti. Se vi sono carenze di dati cronologici dal motore base Streamlit, il sistema di backtest logga warning chiari e torna operativamente "scarico" anziché causare crash che inficerebbero l'intera Dashboard.

---

## Architettura Orientata agli Oggetti (Object Oriented Strategies)

Rispondendo alla richiesta di un sistema **altamente modulare e iterabile**, la piattaforma utilizza una Classe Base (`BaseStrategy`). 

Per creare in futuro una *Strategia Test 02* basterà creare una nuova classe che erediti quella base e implementi solo due step logici:
1. **`prepare_data(df)`**: Caricamento indicatori via `pandas_ta`.
2. **`generate_signals(df, **kwargs)`**: Implementazione regole logiche e restituzione di un DataFrame con le colonne essenziali `Buy_Signal` ed (opzionalmente) `Exit_Signal`.

## Strategia Test 01: La Tripla Confluenza

Il debutto sulla piattaforma è la **Test01Strategy**. Questa è la sua configurazione logica:

### Setup
L'asset deve trovarsi in una zona "a sconto" nel trend. Verifichiamo che la chiusura sia:
- Sotto il **Fair Value** calcolato dai 5 modelli.
- Sotto (o sul) livello ritracciato **Fibo_50** (50%).
- Sopra (o sul) livello target **Fibo_618** (61.8%).

### Trigger di Momentum
Anche in zona *Golden Pocket*, non acquistiamo i classici "coltelli in caduta". Il motore controlla pattern storici rialzisti calcolati dal `finance_logic.py`, come *l'Hammer* o *l'Engulfing*. In mancanza di un pattern d'inversione il segnale non si genera.

### Conferme Quantitative
Alla candela di rigetto uniamo check matematici:
- RSI a 14 periodi in condizione di esaurimento vendite (Sotto **35**).
- Volume giornaliero **superiore** alla M.M. a 20 periodi dei volumi (`Vol_SMA_20`).
- Istogramma del MACD in salita rispetto al giorno precedente.

---

## Il Motore di Backtest Iterativo (`run_backtest`)

Invece di appoggiarsi a librerie lente e monolitiche, usiamo una funzione interna ottimizzata che cicla lungo il tempo simulando gli acquisti e le vendite:

> [!IMPORTANT]
> **Take Profit e Stop Loss Rigidi**  
> Una volta in posizione, il sistema blocca il Take Profit (livello 0 di Fibonacci misurato dall'ultimo swing) ed uno Stop Loss protettivo (livello 786). Se i massimi o i minimi di giornata incrociano questi livelli, la vendita viene simulata a quel prezzo esatto calcolando in autonomia le commissioni preimpostate.

### Uscite di Sicurezza (Exit_Signal)
Oltre agli ordini target statici, la *Test 01* possiede un'uscita di sicurezza algoritmica customizzata: un mix tra RSI surriscaldato (> 70) unito alla creazione di una candela d'inversione opposta (*Shooting Star*). Se questa combinazione avviene in giornata, il backtest chiude al Close giornaliero per difendere il capitale.

L'output verso la UI è un comodissimo e compatto Dizionario contenente: Return %, Win Rate, un _Log_ puntuale di ogni entry/exit e la preziosa _Equity curve_ della strategia.
