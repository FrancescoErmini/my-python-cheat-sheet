# 08_oop

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_oop.py`](00_ricette_oop.py)

**1. MODELLARE DATI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| una classe serve soprattutto a contenere dati. -> @dataclass | [`Prodotto`](00_ricette_oop.py#L46) |
| dati immutabili da usare come chiavi di dict o in set. -> frozen=True | [`Punto`](00_ricette_oop.py#L63) |
| un valore può essere solo uno di un insieme fisso (stati, ruoli). -> Enum | [`Stato`](00_ricette_oop.py#L73) |
| milioni di piccoli oggetti e vuoi meno memoria. -> slots=True | [`Misura`](00_ricette_oop.py#L84) |

**2. METODI E ATTRIBUTI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi scegliere tra metodo di istanza, @classmethod, @staticmethod e @property. | [`Conto`](00_ricette_oop.py#L97) |
| oggetti da confrontare/ordinare (sorted, <, ==) o stampare bene. | [`Versione`](00_ricette_oop.py#L140) |
| la tua classe deve comportarsi come un contenitore (len, for, in, []). | [`Carrello`](00_ricette_oop.py#L164) |

**3. EREDITARIETÀ E COMPOSIZIONE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più classi condividono uno schema fisso e solo alcuni passi cambiano; vuoi IMPEDIRE di istanziare classi incomplete. -> ABC + template method | [`Esportatore`](00_ricette_oop.py#L193) |
| una classe "usa" altre (ha-un catalogo, ha-un esportatore) invece di "essere" una di loro. -> COMPOSIZIONE | [`Negozio`](00_ricette_oop.py#L219) |
| un piccolo comportamento riutilizzabile da aggiungere a più classi diverse. -> MIXIN | [`ConLogMixin`](00_ricette_oop.py#L242) |

**4. TRAPPOLE CLASSICHE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi modificare una copia di una struttura annidata senza toccare l'originale. -> copy.deepcopy | [`copia_sicura()`](00_ricette_oop.py#L262) |
| un parametro opzionale è una lista/dict. -> default None | [`aggiungi_messaggio()`](00_ricette_oop.py#L273) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_instance_class_static_methods.py`](approfondimenti/01_instance_class_static_methods.py) | instance, class, static methods, property | Q28 |
| [`02_dataclass_vs_pydantic.py`](approfondimenti/02_dataclass_vs_pydantic.py) | dataclass vs Pydantic | Q24 |
| [`03_mutable_default_arguments.py`](approfondimenti/03_mutable_default_arguments.py) | mutable default arguments, late binding | Q29 |
| [`04_copy_shallow_vs_deep.py`](approfondimenti/04_copy_shallow_vs_deep.py) | shallow vs deep copy | Q19 |
| [`05_composition_vs_inheritance.py`](approfondimenti/05_composition_vs_inheritance.py) | composition vs inheritance, mixins | Q26 |
| [`06_solid_principles.py`](approfondimenti/06_solid_principles.py) | SOLID principles | Q27 |
