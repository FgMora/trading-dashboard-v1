# 011 Cache Pre-Warming Daemon & Offline UI Optimization

## Obiettivo dell'Aggiornamento
L'obiettivo di questa implementazione, richiesta nel Prompt V26.0, era trasformare il demone in background in un sistema di **"Pre-warming" attivo e resiliente**. Il sistema ora scarica preventivamente i dati storici (storicizzando fino a 5 anni per copertura totale) e i fondamentali di tutti i ticker previsti dall'applicazione, rendendoli immediatamente disponibili e migliorando drasticamente la velocità dell'interfaccia utente (UI), che **ora bypassa gli spinner di caricamento** se i dati locali risultano freschi e disponibili.

## Modifiche Tecniche Implementate

### 1. `data_engine.py` (Motore Dati e Demone)
- **Global Manifest (`get_master_ticker_list`)**: Aggiunta una funzione che crea un registro unificato e deduplicato dei ticker necessari. Unisce asset di base hardcodati (indici macro, forex o cryptovalute chiave come `^GSPC`, `EURUSD=X` e `BTC-USD`) con tutti i ticker attualmente salvati dell'utente all'interno del file `watchlists.json`.
- **Eager Loading nel Demone (`background_sync_worker`)**: 
  - Il worker autonomo non itera più sui `.csv` esistenti in cache con `glob`, ma scansiona proattivamente l'intera `master_ticker_list`.
  - **Prezzi**: Scarica in modalità progressiva `5y` di storico giornaliero per ciascun asset sovrascrivendo l'unified cache `{ticker}_prices.csv` se il file locale ha più di 15 minuti.
  - **Fondamentali**: Effettua il parse del ticker via `yf.Ticker(ticker).info` e genera un documento strutturato in cache `{ticker}_fundamentals.json` se è obsoleto (più di 24 ore).
  - Tutta la logica è racchiusa in statement `try...except Exception: pass` annidati per garantire che una disconnessione di rete o un ban IP per un singolo modulo di YFinance non causi il blocco o crash del demone stesso.
- **Offline Logic & Slicing (`is_prices_cache_fresh` & `slice_dataframe_by_period`)**: `get_data` utilizza la nuova cache unificata da 5 anni. Aggiunta l'utility di calcolo data dinamica per servire all'applicazione intervalli più stretti (es. `1mo` o `1y`) ritagliando on-the-fly i Pandas DataFrame conservati.

### 2. `app.py` (Frontend & UI)
- Sostituita la precedente gestione bloccante di spinner in `Ricerca Titoli` e `Watchlist`.
- **Spinner Interception Bloc**: Avvolto logicamente il rendering con controlli diretti al layer di persistenza `is_prices_cache_fresh()`.
- Se la funzione segnala freschezza locale:
  - Tutte le chiamate (Prezzi pre-scedulati, Fair Value Storico precalcolato localmente, e Metriche di info) confluiscono nella session variable istantaneamente senza triggerare widget Streamlit, **restituendo all'utente i grafici a impatto zero-delay**.
- In assenza di cache (primo avvio o ricerca di asset nuovi ex-novo), compare elegantemente lo spinner `Loading data...` e avvisa del fallback se finisce offline.

## Vantaggi Raggiunti
1. **Zero Latenza UI per la routine di Trading**: Il passaggio tra Ticker della medesima Watchlist avviene senza alcun delay di Fetch, poiché la sincronia avviene totalmente tra il database file-system prelevato in parallelo.
2. **True Offline Resilience Integrata**: Avviando l'applicativo senza connettersi a internet, il framework bypassa automaticamente i timeout di yfinance per l'elenco dei major global assets e mostra l'app in base all'ultimo "giro completo" da 5 minuti che il demone ha compiuto quando era online.
