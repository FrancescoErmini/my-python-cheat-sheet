"""
RICETTE GENERATORI E ITERATORI - dati grandi, lazy, a blocchi, in streaming
============================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 04_generators_iterators/00_ricette_generatori.py`

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. LEGGERE DATI GRANDI SENZA CARICARLI IN MEMORIA

  - leggi_righe()                          file di testo/log enorme da elaborare riga per riga.
  - leggi_jsonl()                          file JSON Lines (un JSON per riga) grande, con righe forse corrotte.
  - leggi_a_chunk_binari()                 file binario grande (upload, hash, copia) da leggere a pezzi.
  - pagine_api()                           un'API restituisce i dati paginati e vuoi iterare su TUTTI gli elementi come se fossero una lista.

2. TRASFORMARE IN PIPELINE

  - pipeline()                             filtra -> trasforma -> aggrega su tanti dati, senza liste intermedie.
  - a_blocchi()                            devi elaborare a gruppi di N (insert nel DB, chiamate API batch).
  - finestra_scorrevole()                  medie mobili, n-grammi, confronti tra elementi consecutivi.
  - senza_duplicati()                      rimuovere duplicati da uno stream mantenendo l'ordine.
  - appiattisci()                          lista di liste (anche a più livelli) da appiattire.
  - unisci_ordinati()                      hai più sequenze GIÀ ordinate (file di log per giorno, shard) e vuoi un unico flusso ordinato.
  - raggruppa_consecutivi()                raggruppare per chiave (es. ordini per cliente).
  - primi_n()                              prendere i primi N elementi di un generatore (anche infinito).

3. ITERATORI E GENERATORI CON STATO

  - Intervallo                             ti chiedono di scrivere un iterabile personalizzato (protocollo iteratore).
  - media_mobile()                         un generatore deve RICEVERE valori nel tempo e mantenere stato (accumulatore, coroutine "classica").
  - genera_id()                            sequenza infinita (id progressivi, retry infiniti, round-robin).
<!-- /INDICE -->
"""
import heapq
import itertools
import json
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any


# =============================================================================
# 1. LEGGERE DATI GRANDI SENZA CARICARLI IN MEMORIA
# =============================================================================
def leggi_righe(path: Path) -> Iterator[str]:
    """
    USA QUANDO: file di testo/log enorme da elaborare riga per riga.
    COSA FA:    il file è già un iteratore lazy: yield di una riga alla volta senza '\\n'.
    ATTENZIONE: non usare read()/readlines(): caricano tutto in RAM.
    """
    with path.open(encoding="utf-8") as f:
        for riga in f:
            yield riga.rstrip("\n")


def leggi_jsonl(path: Path, errori: list | None = None) -> Iterator[dict]:
    """
    USA QUANDO: file JSON Lines (un JSON per riga) grande, con righe forse corrotte.
    COSA FA:    yield di un dict per riga; le righe non valide vengono saltate e
                (opzionale) annotate in `errori`.
    ATTENZIONE: per un UNICO JSON gigante (non jsonl) serve un parser incrementale (ijson).
    """
    with path.open(encoding="utf-8") as f:
        for n, riga in enumerate(f, 1):
            if not riga.strip():
                continue
            try:
                yield json.loads(riga)
            except json.JSONDecodeError:
                if errori is not None:
                    errori.append(n)


def leggi_a_chunk_binari(path: Path, dimensione: int = 1 << 20) -> Iterator[bytes]:
    """
    USA QUANDO: file binario grande (upload, hash, copia) da leggere a pezzi.
    COSA FA:    iter(callable, sentinel): chiama f.read(dimensione) finché restituisce b"".
    ATTENZIONE: apri in modalità "rb".
    """
    with path.open("rb") as f:
        yield from iter(lambda: f.read(dimensione), b"")


def pagine_api(fetch_pagina: Callable[[int], list]) -> Iterator[Any]:
    """
    USA QUANDO: un'API restituisce i dati paginati e vuoi iterare su TUTTI gli elementi
                come se fossero una lista.
    COSA FA:    chiede pagina 1, 2, 3... e fa yield di ogni elemento; si ferma alla
                prima pagina vuota.
    ATTENZIONE: lazy: la pagina successiva viene chiesta solo quando serve.
    """
    pagina = 1
    while elementi := fetch_pagina(pagina):
        yield from elementi
        pagina += 1


# =============================================================================
# 2. TRASFORMARE IN PIPELINE
# =============================================================================
def pipeline(records: Iterable[dict], filtro: Callable[[dict], bool],
             trasforma: Callable[[dict], Any]) -> Iterator[Any]:
    """
    USA QUANDO: filtra -> trasforma -> aggrega su tanti dati, senza liste intermedie.
    COSA FA:    generator expression: ogni elemento attraversa tutta la pipeline
                prima del successivo. Memoria costante.
    ATTENZIONE: un generatore si consuma UNA volta: se ti serve due volte, ricrealo.
    """
    return (trasforma(r) for r in records if filtro(r))


def a_blocchi(items: Iterable, n: int) -> Iterator[list]:
    """
    USA QUANDO: devi elaborare a gruppi di N (insert nel DB, chiamate API batch).
    COSA FA:    islice prende i prossimi N; l'ultimo blocco può essere più corto.
    ATTENZIONE: Python 3.12+: itertools.batched(items, n) fa lo stesso (tuple).
    """
    it = iter(items)
    while blocco := list(itertools.islice(it, n)):
        yield blocco


def finestra_scorrevole(items: Iterable, n: int) -> Iterator[tuple]:
    """
    USA QUANDO: medie mobili, n-grammi, confronti tra elementi consecutivi.
    COSA FA:    deque(maxlen=n): yield di ogni finestra di n elementi consecutivi.
    ATTENZIONE: per coppie consecutive basta itertools.pairwise.
    """
    finestra: deque = deque(maxlen=n)
    for x in items:
        finestra.append(x)
        if len(finestra) == n:
            yield tuple(finestra)


def senza_duplicati(items: Iterable, chiave: Callable = lambda x: x) -> Iterator:
    """
    USA QUANDO: rimuovere duplicati da uno stream mantenendo l'ordine.
    COSA FA:    set dei già visti; yield solo la prima occorrenza.
    ATTENZIONE: il set cresce con i valori distinti. Per liste piccole: dict.fromkeys(lista).
    """
    visti = set()
    for x in items:
        k = chiave(x)
        if k not in visti:
            visti.add(k)
            yield x


def appiattisci(annidato: Iterable) -> Iterator:
    """
    USA QUANDO: lista di liste (anche a più livelli) da appiattire.
    COSA FA:    ricorsione con `yield from`. Per un solo livello: itertools.chain.from_iterable.
    ATTENZIONE: le stringhe sono iterabili: qui sono trattate come elementi singoli.
    """
    for x in annidato:
        if isinstance(x, Iterable) and not isinstance(x, (str, bytes)):
            yield from appiattisci(x)
        else:
            yield x


def unisci_ordinati(*sorgenti: Iterable) -> Iterator:
    """
    USA QUANDO: hai più sequenze GIÀ ordinate (file di log per giorno, shard)
                e vuoi un unico flusso ordinato.
    COSA FA:    heapq.merge: lazy, non carica tutto in memoria.
    ATTENZIONE: se gli input non sono ordinati il risultato non lo è.
    """
    return heapq.merge(*sorgenti)


def raggruppa_consecutivi(items: Iterable, chiave: Callable) -> dict:
    """
    USA QUANDO: raggruppare per chiave (es. ordini per cliente).
    COSA FA:    itertools.groupby raggruppa elementi CONSECUTIVI con stessa chiave.
    ATTENZIONE: devi prima ORDINARE per chiave, altrimenti ottieni gruppi spezzati.
                Alternativa senza ordinamento: defaultdict(list).
    """
    return {k: list(g) for k, g in itertools.groupby(sorted(items, key=chiave), key=chiave)}


def primi_n(items: Iterable, n: int) -> list:
    """
    USA QUANDO: prendere i primi N elementi di un generatore (anche infinito).
    COSA FA:    itertools.islice(items, n).
    ATTENZIONE: i generatori non supportano lo slicing gen[:5].
    """
    return list(itertools.islice(items, n))


# =============================================================================
# 3. ITERATORI E GENERATORI CON STATO
# =============================================================================
class Intervallo:
    """
    USA QUANDO: ti chiedono di scrivere un iterabile personalizzato (protocollo iteratore).
    COSA FA:    __iter__ restituisce un NUOVO generatore a ogni chiamata, quindi
                l'oggetto si può iterare più volte (come range).
    ATTENZIONE: un ITERATORE (con __next__) si consuma una volta; un ITERABILE no.
    """

    def __init__(self, inizio: int, fine: int, passo: int = 1) -> None:
        self.inizio, self.fine, self.passo = inizio, fine, passo

    def __iter__(self) -> Iterator[int]:
        x = self.inizio
        while x < self.fine:
            yield x
            x += self.passo


def media_mobile() -> Iterator[float]:
    """
    USA QUANDO: un generatore deve RICEVERE valori nel tempo e mantenere stato
                (accumulatore, coroutine "classica").
    COSA FA:    `valore = yield media`: send(x) invia un valore e riceve la media aggiornata.
    ATTENZIONE: va "innescato" con next(gen) prima del primo send.
    """
    totale, n, media = 0.0, 0, 0.0
    while True:
        valore = yield media
        totale += valore
        n += 1
        media = totale / n


def genera_id() -> Iterator[int]:
    """
    USA QUANDO: sequenza infinita (id progressivi, retry infiniti, round-robin).
    COSA FA:    itertools.count(); per round-robin su una lista: itertools.cycle(lista).
    ATTENZIONE: mai list() su un generatore infinito: usa islice o next().
    """
    yield from itertools.count(1)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    import tempfile
    p = Path(tempfile.mkdtemp()) / "dati.jsonl"
    p.write_text("\n".join([json.dumps({"id": i, "paese": "IT" if i % 2 else "FR", "prezzo": i})
                            for i in range(10)] + ["{rotta"]), encoding="utf-8")
    err: list = []
    print("leggi_righe:", primi_n(leggi_righe(p), 1))
    print("leggi_jsonl:", sum(1 for _ in leggi_jsonl(p, err)), "record, righe rotte", err)
    print("leggi_a_chunk_binari:", [len(c) for c in leggi_a_chunk_binari(p, 100)])
    db = {1: ["a", "b"], 2: ["c"]}
    print("pagine_api:", list(pagine_api(lambda n: db.get(n, []))))
    print("pipeline:", sum(pipeline(leggi_jsonl(p), lambda r: r["paese"] == "IT", lambda r: r["prezzo"] * 1.22)))
    print("a_blocchi:", list(a_blocchi(range(7), 3)))
    print("finestra_scorrevole:", list(finestra_scorrevole([1, 2, 3, 4], 3)))
    print("senza_duplicati:", list(senza_duplicati([3, 1, 3, 2, 1])))
    print("appiattisci:", list(appiattisci([1, [2, [3, "ab"]], (4,)])))
    print("unisci_ordinati:", list(unisci_ordinati([1, 4, 9], [2, 3, 10])))
    print("raggruppa_consecutivi:", raggruppa_consecutivi(["ape", "bue", "asino"], lambda s: s[0]))
    r = Intervallo(0, 6, 2)
    print("Intervallo:", list(r), list(r))
    m = media_mobile(); next(m)
    print("media_mobile:", [m.send(v) for v in (10, 20, 30)])
    print("genera_id:", primi_n(genera_id(), 3))
