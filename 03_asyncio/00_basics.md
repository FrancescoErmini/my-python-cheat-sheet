# Asyncio: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_asyncio.py`](00_recipes_asyncio.py).

## 1. L'idea: un cameriere solo, tanti tavoli

- Un ristorante con **un solo cameriere** (un solo thread).
- Prende l'ordine al tavolo 1 e lo passa in cucina. **Non resta lì ad aspettare** il piatto: va al tavolo 2, poi al 3.
- Quando un piatto è pronto, torna a quel tavolo e lo serve.
- `await` = "qui devo aspettare: intanto vai a servire altri tavoli".

Un cameriere serve 100 tavoli perché quasi tutto il tempo è **attesa** (cucina, rete). Se invece dovesse **cucinare lui** (calcolo CPU), tutti gli altri tavoli resterebbero fermi.

## 2. Le operazioni

```python
import asyncio

async def f():                 # una "coroutine": una funzione che può mettersi in pausa
    await asyncio.sleep(1)     # pausa: intanto il loop esegue altre coroutine
    return "ok"

risultati = await asyncio.gather(f(), f(), f())   # lancia tutte INSIEME e aspetta tutte
asyncio.run(main())                               # avvia il "cameriere" (event loop) dal codice normale
```

## 3. Lo scheletro, sempre lo stesso

```python
import asyncio
import time


async def scarica(id):
    await asyncio.sleep(0.5)          # <-- qui la chiamata vera: await client.get(url)
    return f"dati-{id}"


async def main():
    # tutte insieme: ~0.5s in totale, non 10 x 0.5s
    risultati = await asyncio.gather(*(scarica(i) for i in range(10)))
    print(risultati)


inizio = time.perf_counter()
asyncio.run(main())                   # punto di ingresso: una volta sola
print(f"{time.perf_counter() - inizio:.1f}s")   # ~0.5s
```

## 4. Cosa succede, passo per passo

1. `asyncio.run(main())` crea l'event loop (il cameriere) ed esegue `main`.
2. `gather` crea 10 coroutine `scarica` e le avvia tutte.
3. La prima arriva a `await asyncio.sleep(0.5)`: si mette in pausa e il loop passa alla seconda, e così via.
4. In un istante tutte e 10 sono "in attesa" contemporaneamente.
5. Dopo 0.5s si risvegliano, restituiscono il risultato; `gather` li raccoglie **nell'ordine** in cui le hai lanciate.
6. `main` stampa e `asyncio.run` chiude il loop.

## Le 3 domande che di solito confondono

**"Se chiamo `scarica(1)` senza await cosa succede?"** Niente: ottieni un oggetto coroutine che non è mai stato eseguito (e un warning). Una coroutine parte solo con `await`, `gather` o `create_task`.

**"Posso usare `requests` o `time.sleep` dentro `async def`?"** No: sono **bloccanti** e fermano il cameriere, quindi tutti i tavoli. Usa librerie async (`httpx.AsyncClient`, `asyncio.sleep`) oppure `await asyncio.to_thread(funzione_bloccante, ...)`.

**"Asyncio è parallelo?"** No, è **concorrente**: un solo thread che non resta mai fermo ad aspettare. Velocizza l'attesa (rete), non i calcoli. Per i calcoli: processi.
