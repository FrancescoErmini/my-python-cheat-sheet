# 12_io_files

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_file.py`](00_ricette_file.py)

**1. LEGGERE E SCRIVERE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| file di testo piccolo da leggere tutto in una volta. | [`leggi_testo()`](00_ricette_file.py#L46) |
| caricare un file di configurazione/dati JSON. | [`leggi_json()`](00_ricette_file.py#L55) |
| scrivere un file che non deve MAI restare a metà (crash durante la scrittura, lettori concorrenti): config, stato, checkpoint. | [`scrivi_json_atomico()`](00_ricette_file.py#L81) |
| esportare una lista di dict in CSV. | [`scrivi_csv()`](00_ricette_file.py#L100) |
| leggere un CSV come dict per riga, convertendo le colonne numeriche. | [`leggi_csv()`](00_ricette_file.py#L112) |
| registrare eventi in append (audit log, JSON Lines). | [`aggiungi_riga_log()`](00_ricette_file.py#L124) |

**2. CERCARE E ELABORARE FILE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| elencare file per estensione/nome, anche nelle sottocartelle. | [`trova_file()`](00_ricette_file.py#L138) |
| verificare integrità o trovare file duplicati. | [`hash_file()`](00_ricette_file.py#L147) |
| tanti file da leggere/elaborare (I/O su disco o rete). | [`elabora_file_in_parallelo()`](00_ricette_file.py#L160) |
| leggere la configurazione da variabili d'ambiente con default e tipi. | [`config_da_ambiente()`](00_ricette_file.py#L180) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_files_json_csv_pathlib.py`](approfondimenti/01_files_json_csv_pathlib.py) | pathlib, reading/writing text, JSON, CSV safely |  |
| [`02_stream_large_files.py`](approfondimenti/02_stream_large_files.py) | streaming large files (JSON Lines) | Q20 |
