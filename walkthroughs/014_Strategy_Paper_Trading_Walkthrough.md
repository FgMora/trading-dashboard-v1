# 014: Struttura Paper Trading e Portafogli Algoritmici

Questo documento sancisce l'espletazione della **Fase 3** del mega-prompt di integrazione Engine. La nostra dashboard non è più solo un cruscotto di consultazione ma un *Paper Trading Floor*.

## 1. Strutturazione del Ledger Contabile (`portfolios.json`)
Per garantire isolamento e scalabilità per molteplici algoritmi di auto-trading futuri, il database `portfolios.json` è stato iniettato all'interno di `app.py` agganciandosi alla variabile di default `DEFAULT_PORTFOLIOS`.

Si compone di:
- **Real_Portfolios**: (In via di sviluppo per la Fase 5). Qui finiscono le transazioni manuali dell'utente.
- **Virtual_Portfolios**: L'albero madre in cui gemma la radice `Algo_Strategia_Test_01`. Contiene metadata importanti come `Current_Cash` da scalare in modo logico a ogni "buy".

## 2. Rilevamento Real-Time dei Setup (Oggi)
Sempre in `app.py`, la section legata alla Tab "Backtest Strategia" ha ora in coda un rilevatore per la contingenza temporale. Quando il modulo quantitativo restituisce il testing, la UI recupera il `df_sig` dal `session_state` e valuta *solo ed esclusivamente l'ultimissima candela aggiornata*.
Se la condizionale booleana `Buy_Signal == True` è confermata al Close d'oggi: 
Scatta l'allarme visibile verde `st.success("🚨 SEGNALE ATTIVO OGGI!")`.

## 3. Paper Trading Gateway Form
Una volta confermata la rottura direzionale, sotto l'alert scatta un sotto-form.
Le feature chiavi del Form:
1. **Acquisizione Dinamica Stop/Take**: Durante il backtesting i fibonacci venivano triturati nel blocco e vaporizzati. Ora sono immagazzinati temporaneamente in `st.session_state` ed estratti a form attivo. L'utente visualizza così le exit rules *giuste* calibrate sul suo specifico timeframe.
2. **Security Checks**: Se il "Current Cash" non supporta l'importo domandato (es: hai 300 euro su 1000 richiesti), il sistema abortisce il click e mostra un `st.error` per fondi insufficienti.
3. **Ledger Entry**: Effettua la trascrizione su disco JSON, salvando Timestamp, Quote, Slice di capitale congelato, e le posizioni vitali per futuri algoritmi di liquidazione ("Posizioni Aperte").

### Next Steps (Fasi Successive)
La naturale conseguenza di questo modulo è introdurre:
1. La sub-tab "Il Mio Portafoglio" sulla Dashboard, per leggere dal file JSON lo stato attuale di queste posizioni, le performance % rispetto al Close Live.
2. Un bottone o "Liquidazione Automatica" per spostare le `Open_Positions` su `Closed_Trades`.
