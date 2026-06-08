# 🏛️ Architettura di Trading Dashboard

L'applicazione è strutturata in moduli altamente specializzati che isolano lo scarico dei dati, l'analisi tecnica, le valutazioni fondamentali e la logica di backtest dal resto dell'interfaccia UI.

## Struttura dei Moduli Base

| Modulo | Responsabilità |
|--------|----------------|
| `app.py` | Entry point principale. Costruisce l'interfaccia utente (UI), disegna le chart avanzate, aggrega l'input dell'utente e controlla la fluidità di navigazione. |
| `data_engine.py` | Motore ("Demone") dedicato allo scarico e al caching dei dati. Fornisce e unisce flussi da Indici Globali, Forex, e Singoli Titoli salvaguardando le chiamate di rete. |
| `finance_logic.py` | Core matematico dell'Analisi Tecnica: implementa tramite librerie standard e vettorizzate gli Indicatori classici e lo Scanner per i pattern di Price Action. |
| `valuation_engine.py` | Modulo delegato alla finanza aziendale e al "Fair Value". Aggrega i parametri di bilancio e restituisce valutazioni di stima interpolando 5 modelli statistici diversi. |
| `strategy_engine.py` | Piattaforma basata sull'approccio Object-Oriented (OOP) per la progettazione e simulazione vettoriale di strategie quantitative, con tracciamento rigoroso degli ingressi e stop loss. |

## Principi Architetturali

### 1. Piattaforma Modulare di Backtesting
La struttura OOP garantisce massima scalabilità: `BaseStrategy` funge da stampo, costringendo ogni nuova strategia a implementare separatamente l'iniezione degli indicatori (`prepare_data`) e la logica decisionale (`generate_signals`). Un motore iterativo a valle consuma i segnali generando trade, detraendo commissioni e calcolando la Win Rate o la curva di Equity.

### 2. Disaccoppiamento Matematico e UI
Tutti gli algoritmi per calcolare Fair Value, P/E Ratios, e logiche candlestick operano nativamente sfruttando la potenza delle matrici Pandas. Questo significa che l'engine analitico non è bloccato dalle esigenze di rendering grafico.

### 3. Persistenza Locale Leggera
I dati visivi aggiunti dall'utente (es. linee di supporto o ritracciamenti di Fibonacci) non si disperdono tra un riavvio e l'altro, in quanto lo stato UI viene deserializzato in file JSON leggerissimi (`levels.json` e `watchlists.json`), consentendo all'engine grafico di rigenerare la scena identica alla chiusura precedente.
