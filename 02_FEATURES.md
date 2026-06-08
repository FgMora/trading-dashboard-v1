# ✨ Funzionalità Dettagliate

Il Trading Dashboard copre l'intero spettro dell'analisi finanziaria integrando il mondo del Trading Discrezionale con l'Ingegneria Quantitativa.

## Analisi Tecnica e Price Action (Motore Nativo)
Non basandosi su librerie "scatola nera", il sistema implementa internamente il calcolo delle figure tecniche:
- **Indicatori Multipli**: RSI, MACD (includendo la Signal Line e l'Istogramma), Bande di Bollinger, Reti multiple di EMA, Stocastico e Parabolic SAR per l'identificazione precoce dei trend. È inoltre disponibile il VWAP Ancorato su specifiche date UI.
- **Scanner Candlestick**: Analisi logica e matematica dell'ombra (wick) e del corpo della candela per individuare:
  - Rifiuti di zona (Rejections): *Hammer*, *Shooting Star*.
  - Inversioni a 2 candele: *Bullish/Bearish Engulfing*, *Inside Bar (Harami)*, *Piercing Line*, *Dark Cloud Cover*.
  - Inversioni strutturali a 3 candele: *Morning Star*, *Evening Star*.
- **Livelli Chart e Convertitore Visivo**: Tracciamento di Linee Gialle (Supporti e Resistenze) e macro-aree per Supply/Demand. Esiste anche un convertitore valutario built-in per comparare cross-currency sul grafico nativo in Dollari o Euro.

## Analisi Fondamentale & Fair Value Models
Il cuore del value-investing è all'interno del `valuation_engine.py` che non si limita a un solo dato, ma fornisce una media robusta estraendo il "Fair Price" combinando 5 pilastri:
1. **Graham Number**: Il modello difensivo storico per stabilire soglie massime ragionevoli.
2. **Multipli sugli Utili (P/E)**: Previsione attualizzata derivante dai P/E target settoriali.
3. **Discounted Cash Flow (DCF)**: Flusso di cassa scontato (solitamente al 9%) con stime di Terminal Value a 5 anni.
4. **Modello Peter Lynch**: Valutazione focalizzata sul PEG ratio, correlando direttamente l'Earnings Growth al Fair Price.
5. **Multipli P/S (Price/Sales)**: Ideale per settori tecnologici o di start-up senza utili (EPS negativo), ancorandosi strettamente al bilancio dei ricavi.

Vengono estratti ed esposti nella UI parametri vitali tra cui P/E Ratio, Debt/Equity, Free Cash Flow, Revenue Growth e i target degli analisti Wall Street.

## Modulo Gestione del Rischio
- **Risk Calculator Integrato**: Permette di imputare prezzo di *Entry*, *Stop Loss*, e capitale protetto, restituendo direttamente la dimensione ideale (Position Sizing) in lotti/azioni e il R:R Ratio calcolato.
- **Risk Metrics Globali**: Matrice di correlazione per controllare la ridondanza di portafoglio, calcolo di Sharpe Ratio e valutazione del Beta vs il Benchmark (es. S&P500).

## Piattaforma di Backtesting 
Il sistema non si limita al calcolo storico, ma simula il trading dal vivo inserendo filtri rigorosi:
- **Strategia Pre-Caricata ("Test 01")**: Un esempio di strategia a *Tripla Confluenza* che fa da filtro. Compera quando il prezzo incrocia livelli di ritracciamento Fibonacci vicino al Fair Value, subordinando l'entrata a segnali di Engulfing e massimi esplosivi dei Volumi accoppiati col MACD rialzista.
- **Dashboard Metriche**: Il backend macina lo storico fornendo curva di rendimento, Log esatto delle operazioni aperte e chiuse e Profit and Loss (PnL) globale.
