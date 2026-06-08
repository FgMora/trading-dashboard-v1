# 016: Sincronizzazione Globale e Auto-Refresh UI

La piattaforma si è evoluta verso una gestione completamente automatizzata e fluida dei dati operativi. Abbiamo rimosso la concezione "legacy" di dover scaricare dati manualmente tramite pulsanti (l'ormai obsoleta pagina Cloud Sync) in favore di un motore proattivo e "vivo".

## 1. Architettura della Global Settings
Al posto della pagina hardware-like, abbiamo introdotto "⚙️ Impostazioni Globali".
Qui è possibile impostare un singolo parametro cardine: **Intervallo di Aggiornamento (in minuti)**.
Questo parametro agisce simultaneamente su due binari separati ma sincronizzati del sistema:

### Binario 1: Motore in Background (`data_engine.py`)
Il demone silenzioso (`background_sync_worker`) è stato convertito da script temporizzato fisso a poller dinamico.
```python
# Legge le configurazioni
refresh_minutes = s.get("auto_refresh_minutes", 15)

# Effettua un check ad alta frequenza (ogni 10s)
# E avvia l'engine massivo solo allo scoccare del timer scelto
if current_time - last_sync_time >= refresh_minutes * 60:
    # Aggiorna CSV su disco
```
> [!NOTE]
> Il thread Python è costruito con `daemon=True`. Significa che nel momento esatto in cui arresti Streamlit (es. premendo CTRL+C sul terminale), il thread viene immediatamente stroncato dal Sistema Operativo. Nessuna perdita di RAM o processi orfani.

### Binario 2: Front-End UI (`app.py`)
Abbiamo installato il componente ufficiale `streamlit-autorefresh`. Mentre il demone dietro le quinte scarica i prezzi più aggiornati per l'S&P, per l'Oro o per l'ultimo stock in watchlist sovrascrivendo i file `.csv`, l'interfaccia si ricarica senza interveto umano:

```python
st_autorefresh(interval=refresh_minutes * 60 * 1000, key="global_refresh")
```
Questo garantisce che al fatidico "tic", l'aggiornamento simultaneo tra Backend (CSV) e Frontend visualizzerà la dashboard reRenderizzata con tutti i calcoli quantitativi istantanei dell'ultima candela disponibile.

## 2. Persistenza Configurazione
L'aggiunta del file `settings.json` garantisce che il tempo da te impostato su Streamlit venga salvato su disco in modo permanente. Al riavvio dell'applicazione su un nuovo server o localmente, l'App caricherà esattamente le frequenze di poll precedenti senza resettare ai noiosi valori di default.
