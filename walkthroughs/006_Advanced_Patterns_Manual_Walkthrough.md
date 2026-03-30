# Walkthrough: High-Performance Algorithmic Pattern Scanner (V22.0)

Abbiamo evoluto ulteriormente il motore di analisi tecnica rendendolo **totalmente indipendente da librerie esterne** (come pandas-ta) per garantire massima affidabilità e velocità di esecuzione su qualsiasi ambiente.

## 1. Implementazione Manuale Vettorializzata (finance_logic.py)
A causa di alcune limitazioni ambientali nell'installazione di moduli pesanti, abbiamo riscritto da zero la logica per i 5 pattern avanzati direttamente in `finance_logic.py` utilizzando l'algebra di Pandas e Numpy. 

Questo significa che il tuo dashboard ora riconosce questi pattern complessi controllando simultaneamente serie storiche di 3 o più candele:
* **🌅 Morning Star:** Rilevamento di 3 candele (Rossa -> Gap/Doji -> Verde di recupero).
* **🌑 Evening Star:** Speculare al precedente (Verde -> Gap/Doji -> Rossa di inversione).
* **🗜️ Inside Bar (Harami):** Rileva quando una candela è completamente contenuta nel range (High-Low) della precedente.
* **↗️ Piercing Line:** Inversione rialzista dove la candela verde chiude oltre il 50% del corpo della precedente rossa.
* **🌩️ Dark Cloud Cover:** Inversione ribassista dove la candela rossa chiude oltre il 50% del corpo della precedente verde.

## 2. Zero Dipendenze, Massima Velocità
Rimuovendo `pandas-ta`, l'applicazione è ora più leggera e immune ad errori di "ModuleNotFoundError". La scansione avviene istantaneamente durante il rendering del grafico.

## 3. UI & Plotly
I controlli rimangono invariati:
* Trovi i 9 pattern totali (4 base + 5 avanzati) nell'expander **🔎 Scanner Pattern Candlestick**.
* Le icone (🌅, 🌑, 🗜️, ↗️, 🌩️) vengono mappate sul grafico con gli offset intelligenti calcolati per non coprire il prezzo.

Adesso puoi lanciare l'app e analizzare i pattern complessi senza preoccuparti di installazioni manuali di librerie esterne!
