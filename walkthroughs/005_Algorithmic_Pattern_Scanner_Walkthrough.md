# Walkthrough: Algorithmic Pattern Scanner (V21.0)

Abbiamo integrato con successo il motore di rilevamento algoritmico dei Pattern classici a candela all'interno della Trading Dashboard.

## 1. Il Motore Matematico (finance_logic.py)
Invece di usare loop lenti che controllano candela per candela, abbiamo scritto un algoritmo **100% Vettorializzato** su base Pandas che valuta l'intero storico in millisecondi.
La funzione `scan_patterns(df)` aggiunge delle colonne logiche (True/False) al DataFrame riconoscendo la matematica nascosta:
* **Engulfing (Bull & Bear):** Valuta i Close e gli Open rispetto alla candela passata tramite la funzione `.shift(1)`.
* **Hammer & Shooting Star:** Calcola la differenza assoluta tra Open e Close per estrarre la dimensione del **Body**, e per sottrazione ricava la lunghezza delle ombre superiori (Upper Wick) e inferiori (Lower Wick). Poi verifica la regola aurea: *ombra lunga almeno il doppio del respiro del corpo*.

## 2. L'interfaccia Utente (app.py)
A ridosso della selezione Watchlist è nato il nuovo modulo:
**🔎 Scanner Pattern Candlestick**
Un pannello pulito che racchiude i 4 pulsanti indipendenti (Toggle):
* 🟢 Bullish Engulfing
* 🔴 Bearish Engulfing
* 🔨 Hammer
* 🌠 Shooting Star

## 3. Rendering Dinamico su Plotly
Se accendi una o più leve, Streamlit passa il DataFrame al motore matematico.
Sul grafico del prezzo vengono posizionati dei "Text Markers" (etichette emoji) esattamente sotto le candele rialziste (Prezzo 'Low' * 0.98 per evitare sovrapposizioni) e sopra le candele ribassiste (Prezzo 'High' * 1.02).

In questo modo i pattern balzano subito all'occhio rendendo l'analisi tecnica visuale ancora più immediata, senza inquinare la legenda grazie all'attributo `showlegend=False`.
