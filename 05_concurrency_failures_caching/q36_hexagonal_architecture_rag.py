"""
Q36 - How do you apply Hexagonal Architecture to a RAG application?

ANSWER: CORE (domain + use cases: retrieve -> build prompt -> generate) imports
        no infrastructure. PORTS = Protocols the core needs (Retriever /
        VectorStore, GraphRepository, DocumentRepository, LLM, Embedder).
        ADAPTERS implement ports for PostgreSQL/pgvector, Neo4j, Qdrant,
        OpenAI/Gemini... and driving adapters (FastAPI, CLI) call the use case.
        COMPOSITION ROOT wires adapters into the core. Separate ports for
        different roles; don't force every DB behind one generic interface.
HOOK:   Ports define contracts; adapters implement them. Dependencies point inward.
KEYWORDS: hexagonal architecture, ports and adapters, clean architecture, RAG,
          retrieval augmented generation, vector store, pgvector, neo4j,
          composition root, use case, driving adapter, driven adapter

LEVELS:
  L1 basic      - core use case + 2 ports + fake adapters
  L2 variant    - multiple retrieval ports (vector + graph + documents) merged in core
  L3 production - driving adapter (HTTP handler sketch), config-based composition root,
                  swapping adapters without touching the core
"""
from dataclasses import dataclass
from typing import Protocol


# ========================= CORE (core.py) =======================================
@dataclass(frozen=True)
class Chunk:
    doc_id: str
    text: str
    score: float


class Embedder(Protocol):                     # driven ports (core -> outside)
    def embed(self, text: str) -> list[float]: ...


class VectorStore(Protocol):
    def search(self, vector: list[float], k: int) -> list[Chunk]: ...


class GraphRepository(Protocol):
    def related(self, doc_id: str) -> list[str]: ...


class DocumentRepository(Protocol):
    def get_text(self, doc_id: str) -> str: ...


class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...


class AskQuestion:                            # use case: pure logic, no SDK imports
    def __init__(self, embedder: Embedder, vectors: VectorStore, graph: GraphRepository,
                 docs: DocumentRepository, llm: LLM, k: int = 2) -> None:
        self.embedder, self.vectors, self.graph = embedder, vectors, graph
        self.docs, self.llm, self.k = docs, llm, k

    def execute(self, question: str) -> str:
        chunks = self.vectors.search(self.embedder.embed(question), self.k)
        doc_ids = {c.doc_id for c in chunks}
        for c in chunks:                                    # expand via knowledge graph
            doc_ids.update(self.graph.related(c.doc_id))
        context = "\n".join(self.docs.get_text(d) for d in sorted(doc_ids))
        return self.llm.generate(f"Context:\n{context}\n\nQuestion: {question}")


# ========================= ADAPTERS (adapters/*.py) ================================
class HashEmbedder:
    def embed(self, text: str) -> list[float]:
        return [float(len(text)), float(sum(map(ord, text)) % 97)]


class InMemoryVectorStore:                    # prod: PgVectorStore / QdrantStore
    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks

    def search(self, vector: list[float], k: int) -> list[Chunk]:
        return sorted(self.chunks, key=lambda c: -c.score)[:k]


class DictGraph:                              # prod: Neo4jGraphRepository (Cypher)
    def __init__(self, edges: dict[str, list[str]]) -> None:
        self.edges = edges

    def related(self, doc_id: str) -> list[str]:
        return self.edges.get(doc_id, [])


class DictDocuments:                          # prod: PostgresDocumentRepository
    def __init__(self, texts: dict[str, str]) -> None:
        self.texts = texts

    def get_text(self, doc_id: str) -> str:
        return self.texts[doc_id]


class EchoLLM:                                # prod: OpenAIAdapter / GeminiAdapter
    def generate(self, prompt: str) -> str:
        return f"[LLM saw {prompt.count(chr(10)) + 1} lines] " + prompt.splitlines()[-1]


# ========================= COMPOSITION ROOT (main.py) ==============================
def build(config: dict) -> AskQuestion:
    docs = {"d1": "Protocols enable structural typing.", "d2": "ABCs use inheritance.",
            "d3": "DI injects dependencies."}
    vectors = InMemoryVectorStore([Chunk("d1", "...", 0.9), Chunk("d2", "...", 0.5)])
    llm = {"echo": EchoLLM}[config["llm"]]()                # swap adapters by config
    return AskQuestion(HashEmbedder(), vectors, DictGraph({"d1": ["d3"]}), DictDocuments(docs), llm)


# ========================= DRIVING ADAPTER (api.py) ================================
def http_handler(body: dict, use_case: AskQuestion) -> dict:
    # FastAPI version:
    #   @app.post("/ask")
    #   def ask(req: AskRequest, uc: AskQuestion = Depends(get_use_case)): ...
    return {"answer": use_case.execute(body["question"])}


if __name__ == "__main__":
    uc = build({"llm": "echo"})
    print(http_handler({"question": "What is structural typing?"}, uc))
