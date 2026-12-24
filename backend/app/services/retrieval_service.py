import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def chunks(text):
    # Paragraph-oriented chunks with overlap-free boundaries.
    paras = [p.strip() for p in text.split("\n") if len(p.strip()) > 35]
    if not paras:
        paras = [text[i:i+900] for i in range(0, len(text), 750)]
    result, buf = [], ""
    for p in paras:
        if len(buf) + len(p) > 900 and buf:
            result.append(buf); buf = ""
        buf += p + "\n"
    if buf: result.append(buf)
    return result or [text[:900]]

def chunk_records(text):
    return [{"chunk_id": f"PB-{i+1:03d}", "text": value, "section": value.split("\n", 1)[0][:120]}
            for i, value in enumerate(chunks(text))]

def _tfidf_retrieve(query, records, top_k):
    docs = [r["text"] for r in records]
    if len(docs) == 1:
        return [{**records[0], "score": 1.0}]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1,2))
    matrix = vectorizer.fit_transform(docs + [query])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    order = scores.argsort()[::-1][:top_k]
    return [{**records[i], "score": round(float(scores[i]), 4)} for i in order if scores[i] > 0] or [{**r, "score": 0.0} for r in records[:top_k]]

def _semantic_retrieve(query, records, top_k):
    """Optional persistent ChromaDB + sentence-transformer retrieval.

    This is deliberately optional so the existing TF-IDF path remains usable
    when the heavier semantic dependencies are not installed.
    """
    import chromadb
    from sentence_transformers import SentenceTransformer
    client = chromadb.PersistentClient(path=os.getenv("CHROMA_PATH", "instance/chroma"))
    collection = client.get_or_create_collection(os.getenv("CHROMA_COLLECTION", "legal_playbook"))
    model = SentenceTransformer(os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
    documents = [r["text"] for r in records]
    embeddings = model.encode(documents, normalize_embeddings=True).tolist()
    collection.upsert(ids=[r["chunk_id"] for r in records], documents=documents, embeddings=embeddings,
                      metadatas=[{"section": r["section"]} for r in records])
    query_embedding = model.encode([query], normalize_embeddings=True).tolist()
    result = collection.query(query_embeddings=query_embedding, n_results=min(top_k, len(records)))
    by_id = {r["chunk_id"]: r for r in records}
    distances = (result.get("distances") or [[]])[0]
    ids = (result.get("ids") or [[]])[0]
    return [{**by_id[item_id], "score": round(float(1 - distance), 4), "retriever": "semantic"}
            for item_id, distance in zip(ids, distances)]

def index_playbook(playbook_text):
    """Index playbook chunks when semantic dependencies are available."""
    records = chunk_records(playbook_text)
    if os.getenv("RETRIEVAL_MODE", "auto").lower() in {"semantic", "auto"}:
        try:
            _semantic_retrieve("legal negotiation playbook", records, 1)
            return {"indexed": True, "mode": "semantic", "chunks": len(records)}
        except Exception:
            pass
    return {"indexed": True, "mode": "tfidf", "chunks": len(records)}

def retrieve_with_metadata(query, playbook_text, top_k=3):
    records = chunk_records(playbook_text)
    mode = os.getenv("RETRIEVAL_MODE", "auto").lower()
    if mode in {"semantic", "auto"}:
        try:
            return _semantic_retrieve(query, records, top_k)
        except Exception:
            if mode == "semantic":
                # Explicit semantic mode still degrades safely for this POC.
                pass
    return _tfidf_retrieve(query, records, top_k)

def retrieve(query, playbook_text, top_k=3):
    return [item["text"] for item in retrieve_with_metadata(query, playbook_text, top_k)]
