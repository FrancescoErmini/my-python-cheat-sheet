# 07_typing

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_typing.py`](00_ricette_typing.py)

**1. BASI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| una funzione può restituire un valore OPPURE niente. | [`cerca_utente()`](00_ricette_typing.py#L47) |
| un parametro accetta solo alcuni valori stringa/numero precisi. | [`imposta_livello()`](00_ricette_typing.py#L57) |
| dict con chiavi fisse (JSON da API) e vuoi tipizzare ogni chiave. | [`Utente`](00_ricette_typing.py#L66) |
| tupla immutabile leggera con campi con nome. | [`Coordinata`](00_ricette_typing.py#L76) |
| due valori hanno lo stesso tipo base ma significato diverso (UserId vs OrderId) e non vuoi confonderli. | [`carica()`](00_ricette_typing.py#L89) |

**2. FUNZIONI E CALLBACK**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| un parametro è una funzione (callback, strategia, handler). | [`applica()`](00_ricette_typing.py#L102) |
| annotare un generatore. | [`numeri()`](00_ricette_typing.py#L111) |
| il tipo di ritorno dipende dal tipo dell'argomento. | [`parse()`](00_ricette_typing.py#L124) |

**3. GENERICI E CONTRATTI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| una funzione lavora su qualunque tipo ma l'output ha lo STESSO tipo dell'input. -> TypeVar | [`primo()`](00_ricette_typing.py#L136) |
| una classe contenitore riutilizzabile per tipi diversi. -> Generic | [`Cache`](00_ricette_typing.py#L146) |
| vuoi un'interfaccia SENZA obbligare all'ereditarietà (duck typing verificato dal checker): dipendenze, fake nei test. -> Protocol | [`Salvabile`](00_ricette_typing.py#L164) |
| scrivi una funzione di controllo e vuoi che il checker "capisca" il tipo dopo l'if. -> TypeGuard | [`e_lista_di_str()`](00_ricette_typing.py#L176) |
| accetti "qualunque cosa" ma vuoi restare type-safe. | [`normalizza()`](00_ricette_typing.py#L186) |
| tipizzare funzioni che accettano/restituiscono coroutine. | [`async esegui()`](00_ricette_typing.py#L198) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_any_vs_object_narrowing.py`](approfondimenti/01_any_vs_object_narrowing.py) | Any vs object, narrowing, TypeGuard | Q14 |
| [`02_generics_typevar.py`](approfondimenti/02_generics_typevar.py) | Generic and TypeVar | Q13 |
| [`03_abc_vs_protocol.py`](approfondimenti/03_abc_vs_protocol.py) | ABC vs Protocol | Q05 |
