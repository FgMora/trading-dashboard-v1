# 017: Robo-Advisor V30.0 & Position Sizing

Questo aggiornamento eleva la dashboard da semplice strumento di analisi a un vero e proprio **Robo-Advisor** con gestione del rischio matematica e scansione massiva automatizzata del mercato.

## 1. Gestione del Rischio Matematica (Position Sizer)
Abbiamo integrato nel nucleo finanziario la formula professionale di Position Sizing.
L'algoritmo non fa più acquisti casuali, ma modula la quantità di azioni da comprare per garantirti che, nella peggiore delle ipotesi (hit dello Stop Loss), tu non perda mai più dell'esatta percentuale di capitale definita nel tuo profilo di rischio.

La matematica sottostante esegue questa equazione ad ogni segnale:
```python
Risk_Amount = Capital * (Risk_Pct / 100)
Risk_Per_Share = Entry_Price - Stop_Loss
Shares_To_Buy = math.floor(Risk_Amount / Risk_Per_Share)
```

## 2. Puntamento (Target) esatto nella Watchlist
Quando apri un grafico nella **Watchlist** e fai partire la simulazione, il sistema ora mostra permanentemente un _box informativo azzurro_ sotto i bottoni, indipendentemente dal fatto che ci sia o meno il setup oggi.

Questo box estrapola in chiaro dal motore algoritmico le variabili dinamiche in tempo reale, ad esempio:
> **Sotto il Fair Value:** €145.2  
> **Sotto il Fibo 50%:** €130.5  
> **Sopra il Fibo 61.8%:** €121.2  

In questo modo sai sempre esattamente a quali livelli grafici l'algoritmo "scatterà".

## 3. Lo Scanner di Auto-Allocazione (La vera magia)
Nella tua pagina **Portfolio**, selezionando il conto `Algo_Strategia_Test_01`, troverai lo spettacolare bottone: **"🚀 Esegui Scansione Globale Watchlist & Alloca Capitale"**.

Cosa succede quando lo clicchi:
1. **Fetch Globale:** Il sistema recupera l'elenco di tutti gli asset su cui tieni gli occhi ( Watchlist + Portfolio ).
2. **Backtest Silente:** In pochi secondi scarica i CSV dal Vault locale ed esegue il test matematico di *Tripla Confluenza (Test 01)* all'insaputa dell'interfaccia utente.
3. **Calcolo Rischio:** Se un asset ha il Semaforo Verde *Oggi*, il Robo-Advisor guarda nel tuo file `portfolios.json`. Vede quanto "Current_Cash" ti è rimasto e invoca la formula del Position Sizer (usando il rischio prestabilito, default 1%).
4. **Execution & Budgeting:** Se i fondi lo permettono, registra l'operazione in maniera differenziale (spostando il cash dai fondi liquidi alla voce Asset Investiti) e traccia precisamente Stop Loss (Fibo 78.6%) e Take Profit (Fibo 0%).

Tutte le operazioni andate a buon fine (o i blocchi per fondi insufficienti) verranno riportati nero su bianco nel **Resoconto Operazioni**.
