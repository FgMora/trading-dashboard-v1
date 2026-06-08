# Trading Dashboard V26.0

![Python](https://img.shields.io/badge/python-3.x-green.svg)
![Finance](https://img.shields.io/badge/finance-quant-blue.svg)

Una dashboard quantitativa avanzata per l'analisi dei mercati finanziari, dotata di valutazioni fondamentali, analisi tecnica, backtesting di strategie custom e monitoraggio del portafoglio.

## 🚀 Caratteristiche Principali

- **Dati Real-time e Watchlist**: Integrazione fluida di indici macro, forex, materie prime e watchlist personalizzate ricaricate dinamicamente.
- **Fair Value & Valutazione Fondamentale**: Motore di valutazione che calcola un prezzo equo aggregando 5 diversi modelli matematici (Graham, Multipli P/E, DCF Semplificato, Peter Lynch, Multipli P/S).
- **Scanner Price Action Nativo**: Identificatore programmatico 100% Python per pattern candlestick d'inversione o continuazione (Engulfing, Hammer, Morning Star, ecc.).
- **Motore di Backtesting OOP**: Architettura modulare (`strategy_engine.py`) per la definizione, l'esecuzione e la validazione di strategie quantitative su logiche vettoriali.
- **Drawing Tools e Livelli**: Salvataggio persistente su disco di supporti, resistenze, livelli di Fibonacci e Supply/Demand Zones.
- **Analisi del Rischio Integrata**: Risk Calculator per Position Sizing, Sharpe Ratio, Matrice di Correlazione e stime Target Price fornite da analisti.

## 📦 Installazione e Avvio

1. Attiva l'ambiente virtuale dedicato: 
   ```bash
   source venv/bin/activate
   ```
2. Installa le dipendenze: 
   ```bash
   pip install -r requirements.txt
   ```
3. Avvia la dashboard: 
   ```bash
   python app.py
   ```

## 📚 Documentazione

Consulta i file di documentazione per esplorare in profondità la struttura e i dettagli matematici del progetto:
- [Architettura del Sistema](01_ARCHITECTURE.md)
- [Funzionalità Dettagliate](02_FEATURES.md)
