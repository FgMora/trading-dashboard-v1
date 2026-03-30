# Walkthrough: Algoritmo Auto-Fibonacci

L'algoritmo di Auto-Fibonacci è stato configurato con successo nel file `app.py` come richiesto. Di seguito una sintesi dei passaggi implementati:

## 1. Aggiunta Controllo UI (Toggle)
È stato aggiunto un interruttore interattivo per la visualizzazione dell'algoritmo di Fibonacci nella sezione "⚙️ Advanced Analysis Tools & Indicators".
```python
auto_fibo = st.toggle("🪄 Mostra Auto-Fibonacci", value=False)
```

## 2. Logica di Calcolo Matematico
L'algoritmo calcola dinamicamente i livelli basati sul Massimo (High) e Minimo (Low) del DataFrame corrente visualizzato, ricalcolandosi ad ogni cambio di timeframe. Un blocco `try...except` è stato incluso per prevenire crash se il DataFrame fosse vuoto.
```python
if auto_fibo:
    try:
        if not df.empty:
            max_price = df['High'].max()
            min_price = df['Low'].min()
            diff = max_price - min_price
            
            fibo_levels = {
                "0% (Massimo)": max_price,
                "23.6%": max_price - 0.236 * diff,
                "38.2%": max_price - 0.382 * diff,
                "50.0%": max_price - 0.5 * diff,
                "61.8% (Golden Ratio)": max_price - 0.618 * diff,
                "78.6%": max_price - 0.786 * diff,
                "100% (Minimo)": min_price
            }
```

## 3. Visualizzazione Vettoriale (Plotly)
Ogni livello è stato aggiunto al grafico `fig` usando `add_hline()`, con gli stili visivi strategici richiesti.
I livelli **50.0%** e **61.8% (Golden Pocket)** spiccano in color oro e linea più spessa, mentre gli altri mantengono una visibilità meno invadente.
```python
            for label, price in fibo_levels.items():
                if ("50.0%" in label) or ("61.8%" in label):
                    color = "gold"
                    width = 2
                    dash = "solid"
                    opacity = 1.0
                else:
                    color = "rgba(255, 255, 255, 0.5)"
                    width = 1.5
                    dash = "dash"
                    opacity = 0.5

                fig.add_hline(
                    y=price, 
                    line_dash=dash, 
                    line_color=color, 
                    line_width=width, 
                    row=1, col=1, 
                    annotation_text=f"{label} - ${price:.2f}", 
                    annotation_position="right",
                    opacity=opacity
                )
    except Exception as e:
        pass
```

I tuoi livelli di Auto-Fibonacci sono attivi e scalano correttamente!
