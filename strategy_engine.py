import pandas as pd
import numpy as np
import logging
import finance_logic

logger = logging.getLogger(__name__)

class BaseStrategy:
    """
    Classe base per tutte le strategie quantitative.
    Ogni nuova strategia deve implementare i metodi:
    - prepare_data(df)
    - generate_signals(df, **kwargs)
    """
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError("Deve essere implementato dalla sottoclasse.")

    def generate_signals(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        raise NotImplementedError("Deve essere implementato dalla sottoclasse.")


class Test01Strategy(BaseStrategy):
    """
    Strategia Test 01 (Tripla Confluenza).
    Richiede:
    - Segnali grafici pre-calcolati: Hammer, Bull_Engulfing, Morning_Star, Piercing, Shooting_Star
    - Fair value e ritracciamenti di Fibonacci (fibo_0, fibo_50, fibo_618, fibo_786)
    """
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            logger.warning("DataFrame vuoto passato a Test01Strategy.prepare_data")
            return pd.DataFrame()

        df_out = df.copy()

        try:
            # 1. Calcolo SMA Volumi
            df_out['Vol_SMA_20'] = df_out['Volume'].rolling(window=20).mean()

            # 2. Calcolo MACD (12, 26, 9)
            ema_12 = df_out['Close'].ewm(span=12, adjust=False).mean()
            ema_26 = df_out['Close'].ewm(span=26, adjust=False).mean()
            macd_line = ema_12 - ema_26
            signal_line = macd_line.ewm(span=9, adjust=False).mean()
            df_out['MACD_Hist'] = macd_line - signal_line

            # 3. Calcolo RSI a 14 periodi (Formula classica di Wilder tramite EWM)
            delta = df_out['Close'].diff()
            gain = delta.where(delta > 0, 0.0)
            loss = -delta.where(delta < 0, 0.0)
            avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
            avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()
            rs = avg_gain / avg_loss
            df_out['RSI_14'] = 100 - (100 / (1 + rs))
            
        except Exception as e:
            logger.error(f"Errore durante il calcolo degli indicatori nativi in prepare_data: {e}")

        # Gestione NaN per i primi periodi del calcolo
        df_out['RSI_14'] = df_out['RSI_14'].fillna(50)
        df_out['MACD_Hist'] = df_out['MACD_Hist'].fillna(0)
        df_out['Vol_SMA_20'] = df_out['Vol_SMA_20'].fillna(0)
        
        return df_out

    def generate_signals(self, df: pd.DataFrame, fair_value: float, fibo_0: float, fibo_50: float, fibo_618: float, fibo_786: float) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame()

        df_out = df.copy()
        
        # 1. Gestione Pattern Mancanti: se mancano, loggiamo l'errore (o alert per cache Streamlit) e li impostiamo in False
        required_patterns_bull = ['Hammer', 'Bull_Engulfing', 'Morning_Star', 'Piercing']
        missing_bull = [p for p in required_patterns_bull if p not in df_out.columns]
        if missing_bull:
            logger.warning(f"Pattern rialzisti mancanti per la strategia Test01: {missing_bull}. (Forzati a False)")
            for p in missing_bull:
                df_out[p] = False

        required_patterns_bear = ['Shooting_Star']
        missing_bear = [p for p in required_patterns_bear if p not in df_out.columns]
        if missing_bear:
            logger.warning(f"Pattern ribassisti mancanti per la strategia Test01: {missing_bear}. (Forzati a False)")
            for p in missing_bear:
                df_out[p] = False

        try:
            # Step 1: Controllo base Fair Value. Se manca, nessun trade generato.
            if fair_value is None or np.isnan(fair_value):
                 logger.warning("Fair value non valido passato a generate_signals. Segnali disabilitati.")
                 setup = pd.Series(False, index=df_out.index)
            else:
                 # Setup: Prezzo <= Fair Value, Prezzo sotto o sul livello 0.5 (fibo_50), Prezzo sopra o al livello 0.618 (fibo_618)
                 # Assumendo che fibo_50 sia un prezzo MAGGIORE di fibo_618 (trend rialzista)
                 setup = (df_out['Close'] <= fair_value) & (df_out['Close'] <= fibo_50) & (df_out['Close'] >= fibo_618)
            
            # Step 2: Trigger price action
            trigger = (df_out['Hammer'] == True) | (df_out['Bull_Engulfing'] == True) | (df_out['Morning_Star'] != 0) | (df_out['Piercing'] != 0)
            
            # Step 3: Conferma di slancio e momentum
            macd_shift = df_out['MACD_Hist'].shift(1).fillna(0)
            conferma = (df_out['Volume'] > df_out['Vol_SMA_20']) & (df_out['RSI_14'] < 35) & (df_out['MACD_Hist'] > macd_shift)
            
            # Segnale Finale
            df_out['Buy_Signal'] = setup & trigger & conferma
            
            # Generazione Segnale di Uscita d'Emergenza
            exit_trigger = (df_out['Shooting_Star'] == True)
            df_out['Exit_Signal'] = (df_out['RSI_14'] > 70) & exit_trigger
            
        except Exception as e:
            logger.error(f"Errore durante la generazione dei segnali vettoriali: {e}")
            df_out['Buy_Signal'] = False
            df_out['Exit_Signal'] = False

        return df_out


def run_backtest(df_signals: pd.DataFrame, fibo_0: float, fibo_786: float, capitale_iniziale: float = 100.0, commissioni: float = 0.001) -> dict:
    """
    Motore di backtesting vettoriale/iterativo per qualsiasi DataFrame contenente 'Buy_Signal' ed (opz.) 'Exit_Signal'.
    Esegue simulazioni applicando Stop Loss rigido (fibo_786) e Take Profit (fibo_0).
    """
    if df_signals is None or df_signals.empty or 'Buy_Signal' not in df_signals.columns:
        logger.warning("DataFrame non idoneo al backtest: colonna 'Buy_Signal' assente o DataFrame vuoto.")
        return {
            'capitale_finale': capitale_iniziale,
            'rendimento_pct': 0.0,
            'win_rate': 0.0,
            'log_operazioni': [],
            'equity_curve': pd.Series(dtype=float)
        }

    capitale = capitale_iniziale
    posizione_aperta = False
    prezzo_ingresso = 0.0
    data_ingresso = None
    
    log_operazioni = []
    equity_list = []
    
    has_exit_signal = 'Exit_Signal' in df_signals.columns

    for index, row in df_signals.iterrows():
        oggi_date = index
        close_price = row['Close']
        low_price = row.get('Low', close_price)
        high_price = row.get('High', close_price)
        
        # Se abbiamo una posizione, verifichiamo se esistono condizioni di uscita oggi:
        if posizione_aperta:
            uscita_effettuata = False
            prezzo_uscita = 0.0
            ragione_uscita = ""

            # Check SL: il Low di oggi ha toccato o bucato lo Stop Loss?
            if low_price <= fibo_786:
                prezzo_uscita = fibo_786 # Vendiamo esattamente al momento del tocco SL
                ragione_uscita = "Stop Loss"
                uscita_effettuata = True
            
            # Check TP: l'High di oggi ha toccato o sfondato il Take Profit?
            elif high_price >= fibo_0:
                prezzo_uscita = fibo_0
                ragione_uscita = "Take Profit"
                uscita_effettuata = True
                
            # Check Exit Signal (Regola di Sicurezza, es. RSI > 70 & reversal pattern sulla candela daily)
            elif has_exit_signal and row['Exit_Signal'] == True:
                prezzo_uscita = close_price # Usciamo al Close signalato
                ragione_uscita = "Exit Signal"
                uscita_effettuata = True
                
            if uscita_effettuata:
                sconto_commissioni = prezzo_uscita * (1 - commissioni) 
                costo_base = prezzo_ingresso * (1 + commissioni)  # Applichiamo fees anche all'entry
                
                # Ritorni generati dal trade
                rendimento_trade = (sconto_commissioni - costo_base) / costo_base
                profitto_perdita_assoluto = capitale * rendimento_trade
                
                capitale += profitto_perdita_assoluto
                
                log_operazioni.append({
                    'Data Entry': data_ingresso,
                    'Prezzo Entry': prezzo_ingresso,
                    'Data Exit': oggi_date,
                    'Prezzo Exit': prezzo_uscita,
                    'Pnl Pct': rendimento_trade * 100,
                    'Ragione': ragione_uscita
                })
                
                posizione_aperta = False
        
        # Scissione blocco di acquisto (non acquistiamo nello stesso giorno in cui vendiamo nel backtest base)
        if not posizione_aperta and row['Buy_Signal'] == True:
            posizione_aperta = True
            prezzo_ingresso = close_price 
            data_ingresso = oggi_date

        # Calcolo M2M (Mark to Market) dell'Equity Curva
        if posizione_aperta:
            valore_posizione_attuale = capitale * (close_price / (prezzo_ingresso * (1 + commissioni)))
            equity_list.append(valore_posizione_attuale)
        else:
            equity_list.append(capitale)

    # Gestione di posizioni in sospeso a fine Dataset
    if posizione_aperta:
        close_price = df_signals.iloc[-1]['Close']
        sconto_commissioni = close_price * (1 - commissioni)
        costo_base = prezzo_ingresso * (1 + commissioni)
        
        rendimento_trade = (sconto_commissioni - costo_base) / costo_base
        capitale += (capitale * rendimento_trade)
        
        log_operazioni.append({
            'Data Entry': data_ingresso,
            'Prezzo Entry': prezzo_ingresso,
            'Data Exit': df_signals.index[-1],
            'Prezzo Exit': close_price,
            'Pnl Pct': rendimento_trade * 100,
            'Ragione': "Period End"
        })

    rendimento_assoluto = ((capitale - capitale_iniziale) / capitale_iniziale) * 100
    vincenti = sum(1 for trade in log_operazioni if trade['Pnl Pct'] > 0)
    totali = len(log_operazioni)
    win_rate = (vincenti / totali * 100) if totali > 0 else 0.0

    return {
        'capitale_finale': capitale,
        'rendimento_pct': rendimento_assoluto,
        'win_rate': win_rate,
        'log_operazioni': log_operazioni,
        'equity_curve': pd.Series(equity_list, index=df_signals.index)
    }
