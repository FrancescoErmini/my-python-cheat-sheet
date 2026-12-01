# 12_io_files

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_files.py`](00_recipes_files.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. READING AND WRITING**

| Use when… | Function |
|---|---|
| a small text file to read in one go. | [`read_text()`](00_recipes_files.py#L48) |
| loading a JSON configuration/data file. | [`read_json()`](00_recipes_files.py#L57) |
| writing a file that must NEVER be left half-written (crash during the write, concurrent readers): config, state, checkpoints. | [`write_json_atomic()`](00_recipes_files.py#L83) |
| exporting a list of dicts to CSV. | [`write_csv()`](00_recipes_files.py#L102) |
| reading a CSV as one dict per row, converting numeric columns. | [`read_csv()`](00_recipes_files.py#L114) |
| recording events in append mode (audit log, JSON Lines). | [`append_log_line()`](00_recipes_files.py#L126) |
| writing a huge number of records produced by a generator without keeping them in memory (exports, logs, datasets). | [`write_jsonl_streaming()`](00_recipes_files.py#L137) |
| two processes/scripts must not run at the same time on the same file or job (overlapping cron jobs). | [`LockFile`](00_recipes_files.py#L152) |

**2. FINDING AND PROCESSING FILES**

| Use when… | Function |
|---|---|
| listing files by extension/name, including subfolders. | [`find_files()`](00_recipes_files.py#L181) |
| verifying integrity or finding duplicate files. | [`hash_file()`](00_recipes_files.py#L190) |
| many files to read/process (disk or network I/O). | [`process_files_in_parallel()`](00_recipes_files.py#L203) |
| reading configuration from environment variables with defaults and types. | [`config_from_env()`](00_recipes_files.py#L223) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_files_json_csv_pathlib.py`](deep_dives/01_files_json_csv_pathlib.py) | pathlib, reading/writing text, JSON, CSV safely |
| [`02_stream_large_files.py`](deep_dives/02_stream_large_files.py) | streaming large files (JSON Lines) |
