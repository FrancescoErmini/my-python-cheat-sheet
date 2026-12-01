# 12_io_files

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_files.py`](00_recipes_files.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. LEGGERE E SCRIVERE**

| Use when… | Function |
|---|---|
| file di testo piccolo da leggere tutto in una volta. | [`leggi_testo()`](00_recipes_files.py#L48) |
| caricare un file di configurazione/dati JSON. | [`leggi_json()`](00_recipes_files.py#L57) |
| scrivere un file che non deve MAI restare a metà (crash durante la scrittura, lettori concorrenti): config, stato, checkpoint. | [`scrivi_json_atomico()`](00_recipes_files.py#L83) |
| esportare una lista di dict in CSV. | [`scrivi_csv()`](00_recipes_files.py#L102) |
| leggere un CSV come dict per riga, convertendo le colonne numeriche. | [`leggi_csv()`](00_recipes_files.py#L114) |
| registrare eventi in append (audit log, JSON Lines). | [`aggiungi_riga_log()`](00_recipes_files.py#L126) |
| scrivere tantissimi record prodotti da un generatore senza tenerli in memoria (export, log, dataset). | [`scrivi_jsonl_streaming()`](00_recipes_files.py#L137) |
| due processi/script non devono girare insieme sullo stesso file o job (cron che si sovrappongono). | [`LockFile`](00_recipes_files.py#L152) |

**2. CERCARE E ELABORARE FILE**

| Use when… | Function |
|---|---|
| elencare file per estensione/nome, anche nelle sottocartelle. | [`trova_file()`](00_recipes_files.py#L181) |
| verificare integrità o trovare file duplicati. | [`hash_file()`](00_recipes_files.py#L190) |
| tanti file da leggere/elaborare (I/O su disco o rete). | [`elabora_file_in_parallelo()`](00_recipes_files.py#L203) |
| leggere la configurazione da variabili d'ambiente con default e tipi. | [`config_da_ambiente()`](00_recipes_files.py#L223) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_files_json_csv_pathlib.py`](deep_dives/01_files_json_csv_pathlib.py) | pathlib, reading/writing text, JSON, CSV safely |
| [`02_stream_large_files.py`](deep_dives/02_stream_large_files.py) | streaming large files (JSON Lines) |
