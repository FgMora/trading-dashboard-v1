# Walkthrough: Advanced Pattern Scanner via Pandas-TA (V22.0)

Abbiamo espanso le capacità del motore algoritmico integrando la libreria specializzata `pandas-ta`.

## 1. Espansione del Motore (finance_logic.py)
In `finance_logic.py`, abbiamo integrato `import pandas_ta as ta` per abilitare il riconoscimento di pattern complessi che richiedono analisi di più candele consecutive (3 o più). 
Abbiamo aggiunto:
* **🌅 Morning Star** (Rialzista)
* **🌑 Evening Star** (Ribassista)
* **🗜️ Inside Bar / Harami** (Compressione/Inversione)
* **↗️ Piercing Line** (Rialzista)
* **🌩️ Dark Cloud Cover** (Ribassista)

L'algoritmo filtra i risultati di `pandas-ta` (che restituisce parametri 100/-100) per identificare i punti esatti nel tempo in cui questi segnali si verificano.

## 2. Nuovi Controlli UI (app.py)
L'expander **🔎 Scanner Pattern Candlestick** è stato riorganizzato per ospitare i nuovi pulsanti in modo ordinato:
* La prima riga mantiene i pattern base (Engulfing, Hammer, Star).
* Nuove righe gestiscono i pattern complessi tramite 5 nuovi **Toggle** indipendenti.

## 3. Visualizzazione sul Grafico
La logica di rendering è stata aggiornata per mappare le nuove colonne del DataFrame:
* **Rialzisti (🌅, ↗️):** Posizionati sotto il **Low** della candela.
* **Ribassisti (🌑, 🌩️):** Posizionati sopra l'**High** della candela.
* **Compressione (🗜️):** Posizionato sotto la candela per indicare l'incertezza/Inside Bar.

Grazie all'uso del calcolo vettoriale, attivare tutti i toggle contemporaneamente non rallenta il caricamento del grafico, mantenendo l'esperienza fluida.
