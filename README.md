# Conteggio Passaggi Ping Pong

Un'applicazione Python per contare automaticamente i passaggi a ping pong da un video, progettata per funzionare anche con video fatti a mano e con basso contrasto (es. pallina bianca su sfondo bianco).

## Caratteristiche
- **Stabilizzazione Video**: Corregge i movimenti della telecamera tracciando gli angoli del tavolo.
- **Rilevamento Ibrido**: Usa sia il colore che il movimento per trovare la pallina.
- **Gestione Colore Intelligente**: Rileva automaticamente se la pallina è bianca e adatta i parametri per migliorare la precisione.

## Installazione

1. Assicurati di avere Python installato.
2. Clona questo repository o scarica i file.
3. Installa le librerie necessarie:

```bash
pip install -r requirements.txt
```

## Utilizzo

Per analizzare un video, esegui il file `main.py` passando il percorso del tuo video:

```bash
python main.py percorso/del/tuo/video.mp4
```

Esempio:
```bash
python main.py IMG_6940.MOV
```

## Guida alla Calibrazione
All'avvio, il programma ti chiederà di configurare la scena. Segui questi passaggi nella finestra "Calibration":

1.  **Seleziona gli Angoli del Tavolo**: Clicca sui 4 angoli del tavolo da ping pong.
    *   L'ordine non è fondamentale, ma cerca di essere preciso.
    *   Questi punti servono a stabilizzare il video.
2.  **Seleziona la Pallina**: Clicca al centro della pallina.
    *   Questo serve al programma per imparare il colore.
3.  **Traccia la Rete**: Clicca due punti per disegnare la linea della rete (dove deve passare la pallina).
4.  **Conferma**: Premi il tasto **`c`** sulla tastiera per iniziare il conteggio.

## Comandi durante l'uso
- **q**: Esce dal programma.
