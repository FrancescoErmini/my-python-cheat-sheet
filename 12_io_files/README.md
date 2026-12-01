# 12_io_files

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_file.py`](00_ricette_file.py)

**1. LEGGERE E SCRIVERE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| file di testo piccolo da leggere tutto in una volta. | [`leggi_testo()`](00_ricette_file.py#L48) |
| caricare un file di configurazione/dati JSON. | [`leggi_json()`](00_ricette_file.py#L57) |
| scrivere un file che non deve MAI restare a metà (crash durante la scrittura, lettori concorrenti): config, stato, checkpoint. | [`scrivi_json_atomico()`](00_ricette_file.py#L83) |
| esportare una lista di dict in CSV. | [`scrivi_csv()`](00_ricette_file.py#L102) |
| leggere un CSV come dict per riga, convertendo le colonne numeriche. | [`leggi_csv()`](00_ricette_file.py#L114) |
| registrare eventi in append (audit log, JSON Lines). | [`aggiungi_riga_log()`](00_ricette_file.py#L126) |
| scrivere tantissimi record prodotti da un generatore senza tenerli in memoria (export, log, dataset). | [`scrivi_jsonl_streaming()`](00_ricette_file.py#L137) |
| due processi/script non devono girare insieme sullo stesso file o job (cron che si sovrappongono). | [`LockFile`](00_ricette_file.py#L152) |

**2. CERCARE E ELABORARE FILE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| elencare file per estensione/nome, anche nelle sottocartelle. | [`trova_file()`](00_ricette_file.py#L181) |
| verificare integrità o trovare file duplicati. | [`hash_file()`](00_ricette_file.py#L190) |
| tanti file da leggere/elaborare (I/O su disco o rete). | [`elabora_file_in_parallelo()`](00_ricette_file.py#L203) |
| leggere la configurazione da variabili d'ambiente con default e tipi. | [`config_da_ambiente()`](00_ricette_file.py#L223) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_files_json_csv_pathlib.py`](approfondimenti/01_files_json_csv_pathlib.py) | pathlib, reading/writing text, JSON, CSV safely |  |
| [`02_stream_large_files.py`](approfondimenti/02_stream_large_files.py) | streaming large files (JSON Lines) | Q20 |
